"""下载有害垃圾 & 塑料 训练图片 — 保存到 dataset_download/ 供人工筛选"""
import os, sys, time, io
from pathlib import Path

# Windows GBK 终端兼容
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

from icrawler.builtin import BingImageCrawler

BASE = Path(__file__).resolve().parent / "dataset_download"

# ─── 有害垃圾 搜索词 ───
HAZARDOUS_QUERIES = [
    "waste batteries AA AAA lithium",
    "used batteries recycling",
    "废旧电池 有害垃圾",
    "废荧光灯管 节能灯",
    "fluorescent light bulb waste",
    "expired medicine bottles pills",
    "废药品 过期药品",
    "waste paint cans bucket",
    "废油漆桶 有害垃圾",
    "pesticide container waste",
    "废杀虫剂 容器",
    "broken thermometer mercury",
    "废温度计 水银",
    "e-waste small electronics",
    "废旧电子产品 小电器",
    "expired cosmetics container",
    "过期化妆品 瓶子",
    "hazardous waste household",
    "纽扣电池 废电池",
    "ink cartridge toner waste",
]

# ─── 塑料 搜索词 ───
PLASTIC_QUERIES = [
    "plastic bottles waste recycling",
    "塑料瓶 废塑料",
    "plastic bags garbage waste",
    "塑料袋 垃圾",
    "plastic food container takeout",
    "塑料餐盒 外卖盒",
    "plastic packaging waste",
    "塑料包装 废弃物",
    "plastic cups disposable",
    "一次性塑料杯",
    "styrofoam packaging waste",
    "泡沫塑料 白色垃圾",
    "plastic straws waste",
    "塑料吸管 垃圾",
    "plastic wrap film waste",
    "plastic bottle caps",
    "shampoo bottle plastic waste",
    "洗浴用品 塑料瓶",
    "plastic bucket container",
    "塑料桶 废品",
]

def download_category(category: str, queries: list[str], max_per_query: int = 100):
    out_dir = BASE / category
    out_dir.mkdir(parents=True, exist_ok=True)

    for i, q in enumerate(queries):
        sub_dir = out_dir / f"q{i+1:02d}_{q[:30].replace(' ','_').replace('/','_')}"
        sub_dir.mkdir(exist_ok=True)

        print(f"\n[{category}] ({i+1}/{len(queries)}) 搜索: {q}")
        crawler = BingImageCrawler(
            downloader_threads=4,
            storage={"root_dir": str(sub_dir)},
        )
        try:
            crawler.crawl(
                keyword=q,
                max_num=min(max_per_query, 120),
                min_size=(100, 100),
                file_idx_offset=0,
            )
        except Exception as e:
            print(f"  ✗ 下载出错: {e}")

        # Bing 有频率限制，搜几次歇一歇
        time.sleep(2)

if __name__ == "__main__":
    print("=" * 60)
    print("  有害垃圾 / 塑料 训练图片下载")
    print(f"  保存到: {BASE}")
    print("  下载完成后请人工筛选，再复制到 dataset/ 对应目录")
    print("=" * 60)

    print("\n\n>> 有害垃圾（20组搜索词）")
    download_category("有害", HAZARDOUS_QUERIES, max_per_query=80)

    print("\n\n>> 塑料（20组搜索词）")
    download_category("塑料", PLASTIC_QUERIES, max_per_query=80)

    # 统计
    print("\n" + "=" * 60)
    for cat in ["有害", "塑料"]:
        d = BASE / cat
        total = sum(1 for _ in d.rglob("*.jpg")) + sum(1 for _ in d.rglob("*.png")) + sum(1 for _ in d.rglob("*.jpeg")) + sum(1 for _ in d.rglob("*.gif")) + sum(1 for _ in d.rglob("*.webp"))
        print(f"  {cat}: 约 {total} 张")
    print("=" * 60)
    print("请打开 dataset_download/ 文件夹人工筛选图片")
