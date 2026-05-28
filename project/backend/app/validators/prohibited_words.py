"""
违禁词库 - Amazon Listing 合规校验
"""

# 标题/描述违禁词
PROHIBITED_WORDS = {
    # 主观评价词
    "best", "#1", "top rated", "hot item", "greatest", "perfect", "amazing",
    "awesome", "incredible", "unbeatable", "superior", "premium",
    
    # 促销词
    "free shipping", "sale", "promotion", "limited time", "discount",
    "clearance", "bogo", "buy one get one", "special offer",
    
    # 引导性词
    "buy now", "order now", "click here", "shop now", "add to cart",
    
    # 时效性词
    "new", "latest", "just released", "brand new", "hot",
    
    # 保证性词
    "guarantee", "guaranteed", "warranty", "money back",
    
    # 竞品比较词
    "better than", "superior to", "unlike", "compared to",
}

# 广告法违禁词（中国卖家常见）
PROHIBITED_WORDS_CN = {
    "最", "第一", "唯一", "顶级", "极致", "绝对",
    "国家级", "世界级", "全球首发", "全网最低",
    "驰名商标", "中国名牌", "国家免检",
}

# 特殊符号
PROHIBITED_CHARS = set("~!$?*^#{}[]")

# 品类审核要求
CATEGORY_REQUIREMENTS = {
    "儿童用品": {"认证": ["CPC"], "说明": "需要儿童产品证书"},
    "食品接触材料": {"认证": ["FDA"], "说明": "需要 FDA 合规证明"},
    "电器": {"认证": ["UL"], "说明": "需要 UL 安全认证"},
    "灯具": {"认证": ["FCC"], "说明": "需要 FCC 认证"},
    "玩具": {"认证": ["CPC", "ASTM"], "说明": "需要 CPC 和 ASTM 测试"},
}


def get_prohibited_words() -> set:
    """获取所有违禁词"""
    return PROHIBITED_WORDS | PROHIBITED_WORDS_CN


def is_prohibited_word(word: str) -> bool:
    """检查是否是违禁词"""
    word_lower = word.lower().strip()
    return word_lower in PROHIBITED_WORDS or word_lower in PROHIBITED_WORDS_CN
