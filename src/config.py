"""全局配置。

Runtime-specific values can be supplied through environment variables so the
repository can be run without committing local paths, credentials, or data.
"""
import os
from pathlib import Path


def _env_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _env_path(name: str, default: Path) -> Path:
    value = os.getenv(name)
    return Path(value).expanduser() if value else default

BASE_DIR = Path(__file__).resolve().parent.parent


def _load_dotenv() -> None:
    """Load simple KEY=VALUE pairs from a local, ignored .env file."""
    env_file = BASE_DIR / ".env"
    if not env_file.exists():
        return
    for raw_line in env_file.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip("\"'")
        if key and key not in os.environ:
            os.environ[key] = value


_load_dotenv()
SRC_DIR = BASE_DIR / "src"
WEB_DIR = SRC_DIR / "web"
UPLOAD_DIR = _env_path("LC_UPLOAD_DIR", BASE_DIR / "uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

DB_PATH = _env_path("LC_DB_PATH", BASE_DIR / "lc_project.db")
DB_PATH.parent.mkdir(parents=True, exist_ok=True)
DB_URL = f"sqlite:///{DB_PATH}"

# AI 配置
AI_MOCK_MODE = _env_bool("LC_AI_MOCK_MODE", False)  # True: 强制使用 mock
AI_CONFIDENCE_THRESHOLD = 0.6  # 低于该置信度提示重拍
AI_NON_RECYCLABLE_THRESHOLD = 0.80  # 四分类最高概率低于此值→判定为非回收物（通用）
AI_NON_RECYCLABLE_THRESHOLD_HAZARDOUS = 0.85  # 有害垃圾专用更严格阈值
AI_MODEL_DIR = _env_path("LC_AI_MODEL_DIR", BASE_DIR / "model")  # 微调模型存放目录
AI_MODEL_PATH = AI_MODEL_DIR / "recycle_classifier.pth"  # 训练好的四分类模型
AI_CLASS_LABELS_PATH = AI_MODEL_DIR / "class_labels.json"

# 品类列表
WASTE_TYPES = ["外卖厨余", "快递纸箱", "塑料", "有害"]  # 四大回收品类

# 旧版兼容（纸箱系统）
CATEGORIES = WASTE_TYPES
GRADES = ["完好", "轻损", "破损", "受潮"]  # 仅纸箱品类使用
PATH_MAP = {
    "完好": "A",
    "轻损": "B",
    "破损": "C",
    "受潮": "C",
}
PATH_DESC = {
    # 旧版兼容
    "A": "共享/再利用",
    "B": "手工改造",
    "C": "直接回收",
    # 新品类去向
    "厌氧消化": "厌氧消化（产沼气）",
    "好氧堆肥": "好氧堆肥（产有机肥）",
    "饲料化": "饲料化（黑水虻/蚯蚓）",
    "共享再利用": "共享/再利用",
    "直接回收": "直接回收",
    "塑料再生": "塑料再生",
    "无害化处理": "无害化处理",
    # 厨余垃圾五种处理工艺
    "厌氧消化工艺": "厌氧消化工艺",
    "发酵产酸工艺": "发酵产酸工艺",
    "三相分离协同焚烧": "三相分离协同焚烧工艺",
    "黑水虻生物转化": "黑水虻生物转化工艺",
    "好氧堆肥工艺": "好氧堆肥工艺",
    "直接混合焚烧": "直接混合焚烧工艺",
    "黑水虻厌氧集成": "黑水虻+厌氧消化集成工艺",
}
# 处理工艺知识库（统一格式：方法+碳减排量+减排原理+技术优势+数据来源）
# 基准情景：卫生填埋 = 0 kg CO₂e/吨
# 厨余数据来源：DB4403/T 468—2024 及清华深研院联合报告(2025)
TREATMENT_KNOWLEDGE = {
    # ---- 厨余垃圾 ----
    "厌氧消化工艺": {
        "title": "厌氧消化工艺",
        "co2_per_ton": -90.82,
        "unit": "kg CO₂e / 吨",
        "principle": "避免填埋产生的甲烷排放（甲烷温室效应是CO₂的28倍），同时沼气发电/提纯生物天然气替代化石能源，沼渣沼液生产有机肥替代化肥。其中甲烷控排贡献约60%，能源替代贡献约30%，肥料替代贡献约10%。",
        "advantage": "减排效果最优，产物附加值高（沼气发电+有机肥双产出）；技术成熟，国内外大规模应用；沼气收集率每提高10%可增加减排约15kg/t。",
        "source": "《环境卫生工程》2025年第3期、DB4403/T 468—2024",
    },
    "发酵产酸工艺": {
        "title": "发酵产酸工艺",
        "co2_per_ton": -81.04,
        "unit": "kg CO₂e / 吨",
        "principle": "通过生物发酵将厨余垃圾中的有机质转化为挥发性脂肪酸（VFA），作为污水处理厂的生物碳源，替代传统葡萄糖、乙酸钠等化工碳源生产过程的高碳排放。",
        "advantage": "处理周期短（仅2~3天，为厌氧消化的1/10），占地面积小；特别适合与大型污水处理厂协同建设；产物附加值高。",
        "source": "同上",
    },
    "三相分离协同焚烧": {
        "title": "三相分离协同焚烧工艺",
        "co2_per_ton": -80.96,
        "unit": "kg CO₂e / 吨",
        "principle": "先通过三相分离技术提取厨余垃圾中的油脂生产生物柴油，分离出的有机固渣送入垃圾焚烧厂焚烧发电。其中油脂制生物柴油贡献约55%的减排量。",
        "advantage": "利用已有焚烧设施降低独立建厂成本；油脂回收+焚烧发电双路径产出；适合与垃圾焚烧厂邻近建设。",
        "source": "同上",
    },
    "好氧堆肥工艺": {
        "title": "好氧堆肥工艺",
        "co2_per_ton": -35,
        "unit": "kg CO₂e / 吨",
        "principle": "通过好氧微生物分解将厨余垃圾转化为腐殖质有机肥，避免填埋甲烷排放，同时替代化肥生产。高温阶段可达50~65℃，能有效杀灭病原菌。",
        "advantage": "技术简单成熟，运行成本低；减量率可达90%以上；现代一体化设备可压缩周期至5~10天；可分散式就地处理。局限性：占地面积较大，需配套除臭系统。",
        "source": "中科院生态环境研究中心（2021）、中国城市环境卫生协会（2024）",
    },
    "直接混合焚烧": {
        "title": "直接混合焚烧工艺",
        "co2_per_ton": -3.01,
        "unit": "kg CO₂e / 吨",
        "principle": "焚烧产生的热量用于发电，替代部分化石能源。但厨余垃圾含水率高（60%~80%），焚烧前需大量能耗干燥，且未充分利用资源化潜力，减排效果极弱。",
        "advantage": "处理简单快速，利用现有焚烧厂设施。局限性：热值低、含水率高导致焚烧效率差，资源化程度最低，低效项目可能出现增排。",
        "source": "同上",
    },
    "黑水虻厌氧集成": {
        "title": "黑水虻+厌氧消化集成工艺",
        "co2_per_ton": -135,
        "unit": "kg CO₂e / 吨",
        "principle": "先通过黑水虻转化厨余垃圾中的易降解有机质，剩余的难降解残渣再进行厌氧消化产沼气。与单一厌氧消化相比，可降低总能耗13%，碳足迹减少34%。",
        "advantage": "减排量最高的组合工艺路线；产品多元化（沼气+昆虫蛋白+有机肥）；消化液产量减少14%；资源消耗减少73%。",
        "source": "《生物通》昆虫养殖耦合厌氧消化环境效益评估（2025）",
    },
    "蚯蚓堆肥工艺": {
        "title": "蚯蚓堆肥工艺",
        "co2_per_ton": -40,
        "unit": "kg CO₂e / 吨",
        "principle": "蚯蚓吞食厨余有机质，在肠道微生物协同下分解为蚯蚓粪——高腐殖质、富氮磷钾的优质有机肥，同时产出虫体蛋白。常温运行（15~25℃），氮素保留率比好氧堆肥高30%~50%。",
        "advantage": "设备极简——泡沫箱加蚯蚓即可启动，无异味可室内运行；蚯蚓粪市场价2~5元/kg；适合社团或班级管理，教学与环保双价值。",
        "source": "《现代农业科技》2023年第21期、中国农业大学有机循环研究院（2024）",
    },
    # ---- 快递纸箱（废纸） ----
    "回收制浆再生": {
        "title": "回收制浆再生工艺",
        "co2_per_ton": -1580,
        "unit": "kg CO₂e / 吨",
        "principle": "替代原生木浆生产，减少4~5m³木材消耗及制浆过程60%~70%的能源消耗和化学品使用，同时避免填埋产生的甲烷排放。",
        "advantage": "减排效果极佳，技术成熟，产业链完善，再生产品有稳定市场；每吨废纸再生可节约17棵大树。",
        "source": "中国造纸协会《造纸工业碳排放核算指南》(2022)、清华大学(2023)",
    },
    "热解制生物炭": {
        "title": "热解制生物炭工艺",
        "co2_per_ton": -427,
        "unit": "kg CO₂e / 吨",
        "principle": "在缺氧环境下将废纸热解为稳定的生物炭，实现长达百年的碳封存；生物炭还可改良土壤，提升土壤碳汇能力。",
        "advantage": "实现长期碳封存（百年尺度）；产物生物炭可改良土壤酸性、保水保肥；热解气可作为辅助能源。",
        "source": "《环境工程技术学报》废纸热解碳封存研究(2024)",
    },
    "蛋托/育苗钵模塑工艺": {
        "title": "蛋托/育苗钵模塑工艺",
        "co2_per_ton": -800,
        "unit": "kg CO₂e / 吨",
        "principle": "废纸箱碎解打浆后直接在模具中热压成型为蛋托、育苗杯等纸模产品。全生命周期GWP仅0.09 kg CO₂ eq/件，为PVC蛋托的12.5%，产品废弃后可自然降解或再次回收制浆。",
        "advantage": "工艺极简，桌面级打浆机加热压模具即可在校内操作；每件减排约87%碳排放；产品为校园花圃刚需耗材。",
        "source": "大连工业大学《包装学报》(霍李江、赵昱，2021)、纸浆模塑行业LCA综合分析",
    },
    "蘑菇培养料制备工艺": {
        "title": "蘑菇培养料制备工艺",
        "co2_per_ton": -600,
        "unit": "kg CO₂e / 吨",
        "principle": "废纸撕碎后作为碳源主料，与麸皮、石膏混合制成菌包栽培食用菌。菌丝降解纤维素转化为子实体，菌渣为富含菌体蛋白的优质有机肥。烟台大学实验证实废纸培养基菌丝生长速率0.31 cm/d，生物学效率71.29%。",
        "advantage": "生长过程可视化，教学价值极高；菌包制作简单无需大型设备；产品可食用或义卖；菌渣二次堆肥或喂蚯蚓，形成无废闭环。",
        "source": "烟台大学《环境与发展》2024年第1期、中国食用菌协会",
    },
    "废纸纤维素隔热材工艺": {
        "title": "废纸纤维素隔热材工艺",
        "co2_per_ton": -1400,
        "unit": "kg CO₂e / 吨",
        "principle": "废纸经碎浆、添加硼酸阻燃剂后干燥成型为纤维素隔热棉/板（导热系数0.035~0.040 W/m·K），替代玻璃棉和岩棉。WANG等（2023）LCA验证碳足迹远低于传统隔热材；法国OneTribe项目实测屋顶隔热减排92%。",
        "advantage": "减排幅度极大（88%~92% vs 矿物棉）；原料零成本（校园废纸/旧试卷）；防火等级B1；产品寿命30年以上。",
        "source": "WANG & WANG, Sustainability (MDPI) 2023 (DOI:10.3390/su152215939)、OneTribe/Riverse项目",
    },
    # ---- 塑料 ----
    "物理回收造粒": {
        "title": "物理回收再生（造粒）工艺",
        "co2_per_ton": -2100,
        "unit": "kg CO₂e / 吨",
        "principle": "将废塑料破碎、清洗、造粒后重新制成塑料制品，替代原生塑料生产。每吨再生PE仅产生0.3~0.6t CO₂e，为原生PE的1/5~1/3。",
        "advantage": "减排效果极佳，技术成熟产业链完善；再生产品可直接进入现有产线；每吨再生塑料可节约石油约2~3吨。",
        "source": "中国循环经济协会《废塑料再生利用减污降碳量评估方法》(2024)",
    },
    "化学回收热解": {
        "title": "化学回收（热解制油）工艺",
        "co2_per_ton": -2500,
        "unit": "kg CO₂e / 吨",
        "principle": "通过热解或解聚将混合废塑料转化为燃油或化工单体，实现全循环利用。与焚烧相比可减少21.5%~50%碳排放。",
        "advantage": "可处理混合/受污染塑料（物理回收无法处理的）；实现全循环利用；碳排放较焚烧降低可达50%。",
        "source": "中国循环经济协会《废塑料化学回收技术和产业发展前沿》(2025)",
    },
    "3D打印线材再生工艺": {
        "title": "3D打印线材再生工艺",
        "co2_per_ton": -1800,
        "unit": "kg CO₂e / 吨",
        "principle": "PET废瓶经清洗、破碎、热熔挤出为1.75mm标准3D打印线材，替代原生PLA/ABS线材。萨塞克斯大学'Precious Bottles'项目实现校园内PET瓶→线材→打印件的本地闭环。",
        "advantage": "原料免费、设备开源（Polyformer等设计可3D打印自制）；本地回收本地使用，消除运输碳排放；打印品可再次回收。",
        "source": "Al Rashid & Koç, Composites Part C (2024)、萨塞克斯大学'Precious Bottles'项目（2023）",
    },
    "生态砖工艺": {
        "title": "生态砖（Ecobrick）工艺",
        "co2_per_ton": -1400,
        "unit": "kg CO₂e / 吨",
        "principle": "将清洁干燥的废软塑料紧密填充于PET瓶中（密度≥0.33 g/ml），制成可承重的建筑模块，化石碳被物理封存而非焚烧释放。全球生态砖联盟（GEA）提供免费开源标准。",
        "advantage": "零设备投入，纯手工制作，人人可参与；碳封存直观可见（每个生态砖≈封存200~500g塑料）；成品直接用于校园建设。",
        "source": "全球生态砖联盟 ecobricks.org、科廷大学500瓶校园项目（2023）、湖南彭桥完小课题实践（2024）",
    },
    "塑木复合材料工艺": {
        "title": "塑木复合材料（WPC）工艺",
        "co2_per_ton": -1800,
        "unit": "kg CO₂e / 吨",
        "principle": "将废塑料（HDPE/PP）与木纤维按40~45%:50~60%比例经挤出或热压成型为塑木型材，替代实木或纯塑料建材。全生命周期分析WPC托盘碳足迹仅为纯HDPE托盘的57%，寿命达66次循环。",
        "advantage": "耐久性远超实木（耐腐、不裂、免漆），寿命可达30年；可100%废弃物生产；产品可再次回收造粒形成闭环。",
        "source": "Brunnhuber et al., Springer 2023、Khan & Horttanainen, LUT University 2023、CarbonEX/ASU项目",
    },
    # ---- 有害垃圾 ----
    "资源化金属回收": {
        "title": "资源化回收（金属回收）工艺",
        "co2_per_ton": -2000,
        "unit": "kg CO₂e / 吨",
        "principle": "从有害垃圾中回收铜、铅、锂、金等金属，替代原生金属开采和冶炼过程的高能耗高排放，同时避免重金属污染环境。",
        "advantage": "减排潜力极大（废铝可达-11000kg/t）；替代原生采矿减少生态破坏；回收贵金属具有显著经济价值。",
        "source": "中国信息通信研究院(2026)、《环境科学》锂电池回收碳足迹(2024)",
    },
    "水泥窑协同处置": {
        "title": "水泥窑协同处置工艺",
        "co2_per_ton": -750,
        "unit": "kg CO₂e / 吨",
        "principle": "利用水泥窑1400℃以上高温彻底分解有毒有害物质；可燃成分替代煤炭，无机成分替代水泥原料。每替代1吨煤炭可减少约0.83吨CO₂排放。",
        "advantage": "高温彻底分解有害物（无二次污染）；可燃成分替代煤炭，无机成分替代水泥原料；利用现有水泥生产线，不需独立建厂。",
        "source": "生态环境部环境发展中心(2026)、中国水泥协会(2024)",
    },
    "电池分类拆解回收工艺": {
        "title": "电池分类拆解回收工艺",
        "co2_per_ton": -2800,
        "unit": "kg CO₂e / 吨",
        "principle": "对校园收集的废旧电池按类型（锂电/镍氢/铅酸/碱性）分类后物理拆解，回收锂、钴、镍、锰等有价金属替代原生采矿冶炼。西安交大'锐锋智锂'团队实现三废零排放；山东科大团队电极剥离效率99.8%。",
        "advantage": "锂电池回收碳足迹仅为原生采矿的1/3~1/2；贵金属经济价值高；校园实验室与宿舍电池集中回收，原料稳定。",
        "source": "澳门科技大学校园电池回收碳减排数据（2020-2024）、西安交大'锐锋智锂'（2023全国金奖）、山东科大'锂想生活'（2024）",
    },
    "荧光灯管汞回收蒸馏工艺": {
        "title": "荧光灯管汞回收蒸馏工艺",
        "co2_per_ton": -750,
        "unit": "kg CO₂e / 吨",
        "principle": "废旧荧光灯管在密闭系统中破碎后，通过真空蒸馏（600°C/30min）将汞气化并冷凝回收，汞脱除至检测不出水平。蒸馏后荧光粉矿相不变，可同步回收稀土。江西格林循环年处理≥1100万支，汞回收率99%。",
        "advantage": "真空蒸馏比常压低约100°C，节能显著；汞回收率99%+；玻璃与稀土同步回收无二次污染。校园每学期更换数百支灯管即构成可观回收量。",
        "source": "LI Tong et al., Energy Reports 2023 Vol.9 Suppl.6 pp.64-72（中南大学/湖南大学）、江西格林循环示范项目",
    },
}
# 服务地址
HOST = os.getenv("LC_HOST", "127.0.0.1")
PORT = int(os.getenv("LC_PORT", "8000"))
PUBLIC_BASE_URL = os.getenv("LC_PUBLIC_BASE_URL", f"http://{HOST}:{PORT}").rstrip("/")

# 反作弊参数
LOCATION_MAX_DISTANCE_M = 100     # GPS 定位最大允许距离（米）
COOLDOWN_SECONDS = 30            # 同点位提交冷却时间（秒）
PHOTO_SIMILARITY_THRESHOLD = 0.15  # 图片相似度阈值（≤15% 差异视为同一物品）
PHOTO_SIMILARITY_RECENT_HOURS = 24  # 图片相似度比对时间范围（小时）
PHOTO_SIMILARITY_SAME_POINT_DAYS = 7     # 同用户同点位图片比对天数
PHOTO_SIMILARITY_CROSS_USER_MINUTES = 3   # 同点位跨用户图片比对分钟数（仅拦截当场传图）
EXIF_MAX_AGE_MINUTES = 5               # 照片 EXIF 拍摄时间最大允许早于当前时间（分钟）
EXIF_MAX_AGE_FOOD_MINUTES = 60         # 厨余类放宽至 1h（先拍后确认的两步流程）
EXIF_ENABLED = _env_bool("LC_EXIF_ENABLED", False)  # 手机端可启用，桌面端默认关闭
SUBMIT_MAX_PER_DAY = 20                # 单用户每日最大投递次数

# 单次投递重量估算（kg/次），用于将每吨减排量折算为单次减碳
WEIGHT_ESTIMATE = {
    "外卖厨余": 0.5,    # 一份外卖残余约500g
    "快递纸箱": 0.2,    # 一个快递纸箱约200g
    "塑料": 0.05,       # 一个塑料瓶约50g
    "有害": 0.1,        # 一节电池/一盏灯泡约100g
}

# Demo 模式：跳过 GPS 定位校验（答辩演示时设为 True）
DEMO_MODE = _env_bool("LC_DEMO_MODE", False)

# 定位参数
GPS_TIMEOUT_MS = 8000            # 浏览器定位超时（毫秒）
GPS_MAX_AGE_MS = 30000           # 浏览器定位缓存有效期（毫秒）
