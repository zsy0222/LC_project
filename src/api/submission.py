"""投递记录接口（含反作弊：定位校验 / 30s 冷却 / 图片相似度去重）"""
import math
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..config import (
    LOCATION_MAX_DISTANCE_M, COOLDOWN_SECONDS,
    PHOTO_SIMILARITY_THRESHOLD, PHOTO_SIMILARITY_RECENT_HOURS,
    PHOTO_SIMILARITY_SAME_POINT_DAYS, PHOTO_SIMILARITY_CROSS_USER_MINUTES,
    EXIF_MAX_AGE_MINUTES, EXIF_MAX_AGE_FOOD_MINUTES, EXIF_ENABLED, SUBMIT_MAX_PER_DAY,
    DEMO_MODE, PUBLIC_BASE_URL,
)
from datetime import date as date_type
from ..database import get_db
from ..models import Point, User, Submission
from ..schemas import SubmissionCreate, SubmissionOut, SubmissionPending, SubmissionConfirm
from ..services.batch_service import get_or_create_batch
from ..services.carbon_service import calc_co2
from ..services.ai_service import compute_photo_hash, is_similar_to_recent, is_exif_too_old
router = APIRouter(tags=["submission"])


def _is_admin(user_id: int, db: Session) -> bool:
    """管理员跳过所有限制"""
    user = db.query(User).get(user_id)
    return user is not None and user.role == "admin"


# ---- 打卡工具（内联，避免循环导入） ----
def _compute_streak(user_id: int, today: date_type, db: Session) -> tuple[int, bool]:
    """统计连续打卡天数"""
    from sqlalchemy import func as sa_func
    rows = (
        db.query(sa_func.date(Submission.ts))
        .filter(Submission.user_id == user_id, Submission.status == "confirmed")
        .distinct()
        .order_by(sa_func.date(Submission.ts).desc())
        .all()
    )
    from datetime import datetime as dt
    dates = []
    for r in rows:
        v = r[0]
        if isinstance(v, str):
            dates.append(date_type.fromisoformat(v))
        elif isinstance(v, dt):
            dates.append(v.date())
        elif isinstance(v, date_type):
            dates.append(v)
    if not dates:
        return 0, True
    streak = 1
    for i in range(1, len(dates)):
        if (dates[i-1] - dates[i]).days == 1:
            streak += 1
        else:
            break
    if dates[0] == today:
        is_today_first = False
    else:
        if (today - dates[0]).days > 1:
            streak = 0
        is_today_first = True
    return streak, is_today_first


def _streak_multiplier(streak: int) -> float:
    if streak >= 30: return 1.5
    if streak >= 14: return 1.3
    if streak >= 7: return 1.2
    if streak >= 3: return 1.1
    return 1.0


def _streak_badge(streak: int) -> dict | None:
    if streak >= 30: return {"title": "零废弃大师", "multiplier": 1.5}
    if streak >= 14: return {"title": "分类高手", "multiplier": 1.3}
    if streak >= 7: return {"title": "分类达人", "multiplier": 1.2}
    if streak >= 3: return {"title": "分类新手", "multiplier": 1.1}
    if streak >= 1: return {"title": "初试分类", "multiplier": 1.0}
    return None


def _haversine(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """计算两点间距离（米），使用 Haversine 公式"""
    r = 6371000
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlam = math.radians(lng2 - lng1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlam / 2) ** 2
    return r * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _parse_gps_points(gps_str: str | None) -> list[tuple[float, float]]:
    """解析 GPS 字符串，支持单点 'lat,lng' 或线段 'lat,lng;lat,lng'"""
    if not gps_str:
        return []
    points = []
    for segment in gps_str.split(";"):
        try:
            parts = segment.strip().split(",")
            if len(parts) >= 2:
                points.append((float(parts[0]), float(parts[1])))
        except (ValueError, IndexError):
            continue
    return points


def _distance_to_segment(user_lat: float, user_lng: float,
                          lat1: float, lng1: float,
                          lat2: float, lng2: float) -> float:
    """计算点到线段的最短距离（米），使用局部笛卡尔近似"""
    # 纬度/经度 → 米 的近似系数（取线段中点的纬度）
    mid_lat = (lat1 + lat2) / 2
    lat_m = 111320.0
    lng_m = 111320.0 * math.cos(math.radians(mid_lat))

    # 转为局部笛卡尔坐标（米）
    ux = (user_lng - lng1) * lng_m
    uy = (user_lat - lat1) * lat_m
    ax = 0.0
    ay = 0.0
    bx = (lng2 - lng1) * lng_m
    by = (lat2 - lat1) * lat_m

    # 计算投影参数 t =  (P-A)·(B-A) / |B-A|²
    bax = bx - ax
    bay = by - ay
    seg_len_sq = bax * bax + bay * bay
    if seg_len_sq < 1e-6:
        # 线段退化为点
        return _haversine(user_lat, user_lng, lat1, lng1)

    t = ((ux - ax) * bax + (uy - ay) * bay) / seg_len_sq
    t = max(0.0, min(1.0, t))  # 夹到 [0,1]

    # 线段上最近点
    cx = ax + t * bax
    cy = ay + t * bay

    # 笛卡尔距离（米）
    dx = ux - cx
    dy = uy - cy
    return math.sqrt(dx * dx + dy * dy)


@router.post("/submission", response_model=SubmissionOut)
def create_submission(data: SubmissionCreate, db: Session = Depends(get_db)):
    """提交一次投递：含定位校验 + 冷却检查 + 图片去重 + 多物品减碳"""

    # ---- 1. 基础校验 ----
    point = db.query(Point).filter(Point.qr_code == data.qr_code).first()
    if not point:
        raise HTTPException(status_code=404, detail="点位不存在")
    user = db.query(User).get(data.user_id)
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")

    # ---- 2. 定位校验（管理员/Demo 模式跳过） ----
    if not DEMO_MODE and not _is_admin(data.user_id, db):
        gps_points = _parse_gps_points(point.gps)
        if gps_points and data.user_lat and data.user_lng:
            # 计算用户到点位区域的最短距离（单点=点到点，线段=点到线段）
            if len(gps_points) == 1:
                dist = _haversine(data.user_lat, data.user_lng, *gps_points[0])
            else:
                # 多点 → 取到最近线段距离
                dist = float("inf")
                for i in range(len(gps_points) - 1):
                    d = _distance_to_segment(data.user_lat, data.user_lng,
                                              *gps_points[i], *gps_points[i + 1])
                    if d < dist:
                        dist = d
            if dist > LOCATION_MAX_DISTANCE_M:
                raise HTTPException(
                    status_code=400,
                    detail=f"定位校验失败：您距回收点约 {dist:.0f} 米（最大允许 {LOCATION_MAX_DISTANCE_M} 米），请到达点位后再投递",
                )

    # ---- 3. 30s 冷却检查（管理员跳过） ----
    if not _is_admin(user.id, db):
        cutoff = datetime.utcnow() - timedelta(seconds=COOLDOWN_SECONDS)
        recent_at_point = (
            db.query(Submission)
            .filter(
                Submission.user_id == user.id,
                Submission.batch_id.like(f"%{point.qr_code}%"),
                Submission.ts >= cutoff,
            )
            .first()
        )
        if recent_at_point:
            remain = COOLDOWN_SECONDS - max(0, (datetime.utcnow() - recent_at_point.ts).total_seconds())
            raise HTTPException(
                status_code=429,
                detail=f"请勿频繁投递：同一回收点需间隔 {COOLDOWN_SECONDS} 秒（剩余 {remain:.0f} 秒）",
            )

    # ---- 3.5 每日投递上限（管理员跳过） ----
    if not _is_admin(user.id, db):
        today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        today_count = (
            db.query(Submission)
            .filter(
                Submission.user_id == user.id,
                Submission.status.in_(["confirmed", "pending"]),
                Submission.ts >= today_start,
            )
            .count()
        )
        if today_count >= SUBMIT_MAX_PER_DAY:
            raise HTTPException(
                status_code=429,
                detail=f"今日投递已达上限（{SUBMIT_MAX_PER_DAY} 次），请明天再来",
            )

    # ---- 4. 图片相似度去重（管理员/外卖厨余跳过） ----
    # 外卖厨余相似图片太多（饭菜外观相近），不做图片去重
    photo_hash = data.photo_hash
    if not _is_admin(user.id, db) and data.waste_type != "外卖厨余":
        # 先确保有 hash（前端可能传，也可能需后端计算）
        if not photo_hash and data.photo:
            try:
                import requests
                resp = requests.get(f"{PUBLIC_BASE_URL}{data.photo}", timeout=5)
                photo_hash = compute_photo_hash(resp.content)
            except Exception:
                photo_hash = ""

        if photo_hash:
            # 4a. 同用户同品类 24h 内去重（原有逻辑）
            similarity_cutoff = datetime.utcnow() - timedelta(hours=PHOTO_SIMILARITY_RECENT_HOURS)
            recent_subs = (
                db.query(Submission)
                .filter(
                    Submission.user_id == user.id,
                    Submission.waste_type == data.waste_type,
                    Submission.ts >= similarity_cutoff,
                )
                .all()
            )
            recent_hashes = [s.photo_hash for s in recent_subs if s.photo_hash]
            too_similar, sim_pct = is_similar_to_recent(photo_hash, recent_hashes, PHOTO_SIMILARITY_THRESHOLD)
            if too_similar:
                raise HTTPException(
                    status_code=400,
                    detail=f"疑似重复投递：与您近期提交的回收物相似度达 {sim_pct * 100:.0f}%，请投放新的回收物品",
                )

            # 4b. 同用户同点位长期去重：防同一张照片在不同天重复用
            same_point_cutoff = datetime.utcnow() - timedelta(days=PHOTO_SIMILARITY_SAME_POINT_DAYS)
            same_point_subs = (
                db.query(Submission)
                .filter(
                    Submission.user_id == user.id,
                    Submission.batch_id.like(f"%{point.qr_code}%"),
                    Submission.ts >= same_point_cutoff,
                )
                .all()
            )
            same_point_hashes = [s.photo_hash for s in same_point_subs if s.photo_hash]
            too_similar2, sim_pct2 = is_similar_to_recent(photo_hash, same_point_hashes, PHOTO_SIMILARITY_THRESHOLD)
            if too_similar2:
                raise HTTPException(
                    status_code=400,
                    detail=f"同一回收点已提交过相似照片（相似度 {sim_pct2 * 100:.0f}%），请勿用旧照片重复打卡",
                )

            # 4c. 同点位跨用户去重：防多人共用同一张照片
            cross_user_cutoff = datetime.utcnow() - timedelta(minutes=PHOTO_SIMILARITY_CROSS_USER_MINUTES)
            cross_user_subs = (
                db.query(Submission)
                .filter(
                    Submission.user_id != user.id,
                    Submission.batch_id.like(f"%{point.qr_code}%"),
                    Submission.ts >= cross_user_cutoff,
                )
                .all()
            )
            cross_hashes = [s.photo_hash for s in cross_user_subs if s.photo_hash]
            if cross_hashes:
                too_similar3, sim_pct3 = is_similar_to_recent(photo_hash, cross_hashes, PHOTO_SIMILARITY_THRESHOLD)
                if too_similar3:
                    raise HTTPException(
                        status_code=400,
                        detail=f"该点位已有其他用户提交了相同照片（相似度 {sim_pct3 * 100:.0f}%），请勿代投或复用他人照片",
                    )

    # ---- 4.5 EXIF 拍摄时间校验（EXIF_ENABLED=False/管理员/Demo 跳过，厨余放宽） ----
    # 代码保留，手机端启用时设 EXIF_ENABLED=True
    if EXIF_ENABLED and not DEMO_MODE and not _is_admin(user.id, db) and data.photo:
        max_age = EXIF_MAX_AGE_FOOD_MINUTES if data.waste_type == "外卖厨余" else EXIF_MAX_AGE_MINUTES
        try:
            import requests as req_exif
            r = req_exif.get(f"{PUBLIC_BASE_URL}{data.photo}", timeout=5)
            too_old, exif_reason = is_exif_too_old(r.content, max_age)
            if too_old:
                raise HTTPException(status_code=400, detail=exif_reason)
        except HTTPException:
            raise
        except Exception:
            pass  # 读取失败（非 JPEG 等）不拦截

    # ---- 5. 归入批次 + 计算碳减排 ----
    item_count = data.item_count or 1
    batch = get_or_create_batch(db, point, data.waste_type, data.grade)
    co2_per_item = calc_co2(db, data.waste_type, batch.destination or "C")
    total_co2 = round(co2_per_item * item_count, 3)

    sub = Submission(
        user_id=user.id,
        batch_id=batch.id,
        photo=data.photo,
        ai_category=data.category,
        ai_grade=data.grade,
        ai_score=data.score,
        co2_saved=total_co2,
        photo_hash=photo_hash,
        item_count=item_count,
        waste_type=data.waste_type,
    )
    # 打卡倍率
    streak, is_today_first = _compute_streak(user.id, date_type.today(), db)
    if is_today_first: streak += 1
    final_multiplier = _streak_multiplier(streak)
    bonus_co2 = round(total_co2 * (final_multiplier - 1.0), 3)
    badge = _streak_badge(streak)
    db.add(sub)
    user.carbon_score = float(user.carbon_score or 0) + total_co2 + bonus_co2
    db.commit()
    db.refresh(sub)
    # 注入打卡信息到响应
    sub.streak = streak
    sub.streak_multiplier = final_multiplier
    sub.streak_badge = badge["title"] if badge else None
    sub.is_today_first = is_today_first
    return sub


@router.get("/user/{user_id}/submissions")
def list_user_submissions(user_id: int, db: Session = Depends(get_db)):
    rows = (
        db.query(Submission)
        .filter(Submission.user_id == user_id)
        .order_by(Submission.ts.desc())
        .all()
    )
    return [
        {
            "id": s.id,
            "batch_id": s.batch_id,
            "photo": s.photo,
            "category": s.ai_category,
            "waste_type": s.waste_type,
            "grade": s.ai_grade,
            "score": s.ai_score,
            "co2_saved": s.co2_saved,
            "item_count": s.item_count,
            "status": s.status,
            "ts": s.ts.isoformat(),
        }
        for s in rows
    ]


@router.get("/submission/cooldown")
def check_cooldown(user_id: int, qr_code: str, db: Session = Depends(get_db)):
    """查询用户在某点位的冷却剩余时间（管理员永远无冷却）"""
    if _is_admin(user_id, db):
        return {"cooldown": False, "remain_seconds": 0}
    point = db.query(Point).filter(Point.qr_code == qr_code).first()
    if not point:
        raise HTTPException(status_code=404, detail="点位不存在")
    cutoff = datetime.utcnow() - timedelta(seconds=COOLDOWN_SECONDS)
    recent = (
        db.query(Submission)
        .filter(
            Submission.user_id == user_id,
            Submission.batch_id.like(f"%{qr_code}%"),
            Submission.ts >= cutoff,
        )
        .order_by(Submission.ts.desc())
        .first()
    )
    if not recent:
        return {"cooldown": False, "remain_seconds": 0}
    elapsed = (datetime.utcnow() - recent.ts).total_seconds()
    remain = max(0, COOLDOWN_SECONDS - elapsed)
    return {"cooldown": True if remain > 0 else False, "remain_seconds": round(remain, 1)}


@router.post("/submission/pending", response_model=SubmissionOut)
def create_pending(data: SubmissionPending, db: Session = Depends(get_db)):
    """两步分离第一步：外卖厨余拍照，不限地点，只创建 pending 记录"""
    user = db.query(User).get(data.user_id)
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")

    sub = Submission(
        user_id=user.id,
        batch_id="PENDING",
        photo=data.photo,
        ai_category=data.category,
        ai_grade="",
        ai_score=data.score,
        photo_hash=data.photo_hash,
        item_count=max(1, data.item_count),
        status="pending",
        waste_type=data.waste_type,
        co2_saved=0.0,
    )
    db.add(sub)
    db.commit()
    db.refresh(sub)
    return sub


@router.post("/submission/{sub_id}/confirm", response_model=SubmissionOut)
def confirm_submission(sub_id: int, data: SubmissionConfirm, db: Session = Depends(get_db)):
    """两步分离第二步：到达分类点，GPS校验通过后确认投递"""
    sub = db.query(Submission).get(sub_id)
    if not sub:
        raise HTTPException(status_code=404, detail="记录不存在")
    if sub.user_id != data.user_id:
        raise HTTPException(status_code=403, detail="无权操作他人记录")
    if sub.status != "pending":
        raise HTTPException(status_code=400, detail=f"记录状态为 {sub.status}，不可确认")

    # 此处定位逻辑与 create_submission 相同，不重复校验
    point = db.query(Point).filter(Point.qr_code == data.qr_code).first()
    if not point:
        raise HTTPException(status_code=404, detail="点位不存在")

    if not DEMO_MODE and not _is_admin(data.user_id, db):
        gps_points = _parse_gps_points(point.gps)
        if gps_points and data.user_lat and data.user_lng:
            if len(gps_points) == 1:
                dist = _haversine(data.user_lat, data.user_lng, *gps_points[0])
            else:
                dist = float("inf")
                for i in range(len(gps_points) - 1):
                    d = _distance_to_segment(data.user_lat, data.user_lng,
                                              *gps_points[i], *gps_points[i + 1])
                    if d < dist:
                        dist = d
            if dist > LOCATION_MAX_DISTANCE_M:
                raise HTTPException(
                    status_code=400,
                    detail=f"定位校验失败：距回收点 {dist:.0f} 米（限制 {LOCATION_MAX_DISTANCE_M} 米）",
                )

    # ---- 图片去重（confirm 阶段，外卖厨余跳过） ----
    if not _is_admin(data.user_id, db) and sub.photo_hash and (sub.waste_type or sub.ai_category) != "外卖厨余":
        # 同用户同品类 24h
        scut = datetime.utcnow() - timedelta(hours=PHOTO_SIMILARITY_RECENT_HOURS)
        own_hashes = [
            s.photo_hash for s in
            db.query(Submission).filter(
                Submission.user_id == data.user_id,
                Submission.id != sub.id,
                Submission.waste_type == (sub.waste_type or sub.ai_category),
                Submission.ts >= scut,
            ).all()
            if s.photo_hash
        ]
        ts, sp = is_similar_to_recent(sub.photo_hash, own_hashes, PHOTO_SIMILARITY_THRESHOLD)
        if ts:
            raise HTTPException(status_code=400, detail=f"疑似重复投递：与您近期提交的回收物相似度达 {sp * 100:.0f}%")

        # 同点位跨用户去重
        cross = [
            s.photo_hash for s in
            db.query(Submission).filter(
                Submission.user_id != data.user_id,
                Submission.batch_id.like(f"%{point.qr_code}%"),
                Submission.ts >= datetime.utcnow() - timedelta(minutes=PHOTO_SIMILARITY_CROSS_USER_MINUTES),
            ).all()
            if s.photo_hash
        ]
        if cross:
            ts2, sp2 = is_similar_to_recent(sub.photo_hash, cross, PHOTO_SIMILARITY_THRESHOLD)
            if ts2:
                raise HTTPException(status_code=400, detail=f"该点位已有其他用户提交了相同照片（相似度 {sp2 * 100:.0f}%），请勿代投或复用他人照片")

    # 归入批次
    batch = get_or_create_batch(db, point, sub.waste_type, "")
    co2 = calc_co2(db, sub.waste_type, batch.destination or "C")
    total_co2 = round(co2 * sub.item_count, 3)

    sub.batch_id = batch.id
    sub.co2_saved = total_co2
    sub.status = "confirmed"
    user = db.query(User).get(data.user_id)
    # 打卡倍率
    streak, is_today_first = _compute_streak(user.id, date_type.today(), db) if user else (0, True)
    if is_today_first: streak += 1
    final_multiplier = _streak_multiplier(streak)
    bonus_co2 = round(total_co2 * (final_multiplier - 1.0), 3)
    badge = _streak_badge(streak)
    if user:
        user.carbon_score = float(user.carbon_score or 0) + total_co2 + bonus_co2
    db.commit()
    db.refresh(sub)
    # 注入打卡信息
    sub.streak = streak
    sub.streak_multiplier = final_multiplier
    sub.streak_badge = badge["title"] if badge else None
    sub.is_today_first = is_today_first
    return sub


@router.get("/submission/pending/{user_id}")
def list_pending(user_id: int, db: Session = Depends(get_db)):
    """查询用户待确认列表，超过24小时自动过期"""
    cutoff = datetime.utcnow() - timedelta(hours=24)
    rows = (
        db.query(Submission)
        .filter(
            Submission.user_id == user_id,
            Submission.status == "pending",
            Submission.ts >= cutoff,
        )
        .order_by(Submission.ts.desc())
        .all()
    )
    # 过期处理
    expired = (
        db.query(Submission)
        .filter(
            Submission.user_id == user_id,
            Submission.status == "pending",
            Submission.ts < cutoff,
        )
        .all()
    )
    for s in expired:
        s.status = "expired"
    if expired:
        db.commit()

    return [
        {
            "id": s.id, "waste_type": s.waste_type, "category": s.ai_category,
            "photo": s.photo, "item_count": s.item_count,
            "ts": s.ts.isoformat(), "status": s.status,
        }
        for s in rows
    ]
