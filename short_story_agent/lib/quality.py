from __future__ import annotations

from collections import Counter
from copy import deepcopy
from typing import Any


PAYOFF_TERMS = (
    "打脸",
    "曝光",
    "证据",
    "录音",
    "账本",
    "逮捕",
    "手铐",
    "审讯",
    "宣判",
    "下跪",
    "跪",
    "签",
    "滚",
    "收回",
    "反噬",
    "咬碎",
    "撕",
    "轰",
    "王",
    "清算",
)

NEXT_HOOK_TERMS = (
    "？",
    "!",
    "！",
    "谁",
    "什么",
    "身后",
    "突然",
    "电话",
    "短信",
    "名单",
    "证据",
    "暗格",
    "钥匙",
    "血",
    "声音",
    "脚步",
    "出现",
    "等你",
    "下一个",
    "真相",
    "门开",
    "抬头",
)

GENERIC_PLAN_WORDS = (
    "推进剧情",
    "制造悬念",
    "情绪升级",
    "埋伏笔",
    "继续铺垫",
    "展现愤怒",
    "表现痛苦",
)

LOCAL_CULTURE_HIGH_FIT_TOPICS = (
    "婚姻家庭",
    "出轨离婚",
    "财产继承",
    "保姆雇主",
    "婆媳彩礼",
    "医院病房",
    "职场公司",
    "校园同学",
    "小区邻里",
    "真假千金",
    "赘婿豪门",
)

LOCAL_LIFE_ANCHORS = (
    "老公",
    "老婆",
    "丈夫",
    "妻子",
    "婆婆",
    "公公",
    "岳父",
    "岳母",
    "小区",
    "物业",
    "保姆",
    "月嫂",
    "婚房",
    "彩礼",
    "户口",
    "房产证",
    "银行卡",
    "微信",
    "转账",
    "医院",
    "病房",
    "护士",
    "公司",
    "老板",
    "同事",
    "会议室",
    "会议",
    "股东",
    "投资人",
    "项目",
    "方案",
    "合同",
    "融资",
    "股份",
    "股权",
    "审计",
    "邮件",
    "源文件",
    "时间戳",
    "办公室",
    "团队",
    "产品",
    "用户",
    "发布会",
    "商业计划书",
    "路演",
    "学校",
    "老师",
    "监控",
    "派出所",
    "法院",
    "律师",
    "遗产",
    "财产",
    "离婚",
    "出轨",
)

TRANSLATIONESE_MARKERS = (
    "哦，我的",
    "亲爱的朋友",
    "上帝啊",
    "该死的",
    "布朗",
    "史密斯",
    "凯尔",
    "瓦里克",
    "瑟拉",
    "吉迪恩",
)

AI_CLICHE_PHRASES = (
    "命运齿轮",
    "众人震惊",
    "空气安静",
    "她终于明白",
    "他终于明白",
    "一切都变了",
    "眼底闪过",
    "心中一颤",
    "情绪涌上心头",
    "仿佛",
    "似乎",
    "微微",
    "缓缓",
)

FORMAT_DISORDER_MARKERS = (
    "##",
    "###",
    "```",
    "本文",
    "本章主要",
    "剧情报告",
    "总结",
    "以下是",
)

HOLLOW_WATER_TERMS = (
    "命运",
    "齿轮",
    "人生",
    "情绪",
    "高级",
    "复杂",
    "沉重",
    "压抑",
    "震惊",
    "安静",
    "转折",
    "未来",
)

UPLOAD_TAGS = {
    "main": [
        "婚姻家庭",
        "女生生活",
        "男生生活",
        "现言甜宠",
        "虐心婚恋",
        "青春虐恋",
        "男生情感",
        "女性成长",
        "悬疑惊悚",
        "玄幻仙侠",
        "宫斗宅斗",
        "男频衍生",
        "女频衍生",
        "年代",
        "纯爱",
        "其他",
        "古言甜宠",
        "古风世情",
        "都市日常",
        "男频脑洞",
        "女频脑洞",
        "民国旧影",
        "古言虐恋",
        "历史古代",
    ],
    "plot": [
        "追妻火葬场",
        "追夫火葬场",
        "真假千金",
        "先婚后爱",
        "打脸逆袭",
        "破镜重圆",
        "系统",
        "金手指",
        "大女主",
        "女性互助",
        "穿越",
        "重生",
        "暗恋",
        "婚恋",
        "权谋",
        "架空",
        "养崽文",
        "团宠",
        "无限流",
        "末日求生",
        "游戏动漫",
        "规则怪谈",
        "民间奇闻",
        "影视",
        "科幻",
        "推理",
        "直播",
        "升级流",
        "外卖",
        "鉴宝",
        "黑道",
        "都市江湖",
        "都市异能",
    ],
    "role": [
        "白月光",
        "霸总",
        "婆媳",
        "青梅竹马",
        "姐弟恋",
        "凤凰男",
        "校花校草",
        "女配",
        "医生",
        "替身",
        "病娇",
        "赘婿",
        "校霸",
        "影帝影后",
        "萌宝",
        "糙汉",
        "万人迷",
        "女总裁",
        "奶爸",
        "神医",
        "特种兵",
        "首富",
        "魔法",
        "吸血鬼",
        "欧美帮派",
        "狼人",
    ],
    "emotion": ["先虐后甜", "甜宠", "虐文", "爽文", "救赎", "惊悚", "励志", "沙雕搞笑"],
    "background": ["家庭", "职场", "校园", "娱乐圈", "现代", "古代", "豪门世家", "西幻魔法", "西方古典", "西方现代"],
}


def count_chars_no_space(text: str) -> int:
    return len("".join(text.split()))


def build_story_stats(
    chapter_texts: list[str],
    *,
    min_total_chars: int = 6000,
    preferred_min_chars: int = 10000,
    preferred_max_chars: int = 20000,
) -> dict[str, Any]:
    chapter_stats = []
    total_chars = 0
    for index, text in enumerate(chapter_texts, start=1):
        char_count = count_chars_no_space(text)
        total_chars += char_count
        chapter_stats.append({"chapter": index, "chars_no_space": char_count})

    warnings = []
    if total_chars < preferred_min_chars:
        warnings.append(f"低于推荐最低字数 {preferred_min_chars}，建议扩写到 1-2 万字。")
    if total_chars > preferred_max_chars:
        warnings.append(f"高于推荐最高字数 {preferred_max_chars}，建议检查节奏是否拖沓。")

    platform_review = review_platform_low_quality("\n".join(chapter_texts))
    if platform_review["risk_level"] == "high":
        warnings.append("平台低质风险高：疑似格式混乱、结构异常、空洞水文或AI粗制滥造。")
    elif platform_review["risk_level"] == "medium":
        warnings.append("平台低质风险中：建议人工检查格式、重复句和空洞铺垫。")

    return {
        "total_chars_no_space": total_chars,
        "min_total_chars": min_total_chars,
        "meets_minimum": total_chars >= min_total_chars,
        "preferred_min_chars": preferred_min_chars,
        "preferred_max_chars": preferred_max_chars,
        "meets_preferred_minimum": total_chars >= preferred_min_chars,
        "preferred_range": f"{preferred_min_chars}-{preferred_max_chars}",
        "quality_warnings": warnings,
        "platform_low_quality_review": platform_review,
        "chapters": chapter_stats,
    }


def apply_chapter_quality_gates(
    review: dict[str, Any],
    chapter_text: str,
    chapter_plan: dict[str, Any],
    *,
    chapter_count: int,
    bible: dict[str, Any] | None = None,
    input_data: dict[str, Any] | None = None,
) -> dict[str, Any]:
    gated = deepcopy(review)
    gated.setdefault("scores", {})
    gated.setdefault("fatal_issues", [])
    gated.setdefault("revision_priorities", [])

    char_count = count_chars_no_space(chapter_text)
    gated["chapter_char_count"] = char_count

    caps: list[tuple[float, str, str, str]] = []

    def add_issue(max_score: float, verdict: str, issue: str, fix: str) -> None:
        caps.append((max_score, verdict, issue, fix))
        if issue not in gated["fatal_issues"]:
            gated["fatal_issues"].append(issue)
        gated["revision_priorities"].append(
            {
                "priority": len(gated["revision_priorities"]) + 1,
                "issue": issue,
                "evidence": _short_evidence(chapter_text),
                "fix": fix,
            }
        )

    if char_count < 700:
        add_issue(6.8, "rewrite", "单章少于700字，必须重写", "扩写本章冲突、打脸和结尾钩子。")
    elif char_count < 900:
        add_issue(7.5, "needs_revision", "单章少于900字，留存风险高", "补足本章中段反击和对话拉扯。")

    if int(chapter_plan.get("chapter", 0)) == chapter_count and char_count < 1000:
        add_issue(7.5, "needs_revision", "最终章太短，像尾声而不是最终清算", "加入最终处刑、反悔打脸和公开身份。")

    for key, label in (
        ("local_conflict", "本章冲突"),
        ("local_payoff", "本章爽点"),
        ("next_conflict_preview", "下一章预热"),
    ):
        value = str(chapter_plan.get(key, "")).strip()
        if not value:
            add_issue(7.0, "needs_revision", f"章节规划缺少{label}", f"补充清晰的{label}。")
        elif any(word in value for word in GENERIC_PLAN_WORDS):
            add_issue(7.8, "needs_revision", f"{label}太抽象", f"把{label}改成具体动作、物件或对话。")

    if not _has_any(chapter_text, PAYOFF_TERMS):
        add_issue(8.0, "needs_revision", "本章缺少可感知的打脸/揭露/清算动作", "加入证据公开、敌人失态、主角收回利益或当场处置。")

    is_final = int(chapter_plan.get("chapter", 0)) == chapter_count
    if not is_final and not _has_any(chapter_text[-260:], NEXT_HOOK_TERMS):
        add_issue(8.0, "needs_revision", "结尾没有下一章冲突钩子", "卡在新证据、新敌人、新选择压力或敌人意识到不对的一瞬间。")

    if is_final and not _has_any(chapter_text[-500:], PAYOFF_TERMS):
        add_issue(8.0, "needs_revision", "最终章结尾缺少最终爽点", "结尾必须保留最终身份、最终判决、最终下跪或最终收回。")

    quote_count = chapter_text.count("“") + chapter_text.count('"')
    if quote_count < 4:
        add_issue(8.2, "needs_revision", "对话不足，手机端节奏偏慢", "增加短句对话、质问、嘴硬和反击。")

    culture = review_local_culture_fit(chapter_text, bible=bible or {}, input_data=input_data or {})
    gated["local_culture_fit"] = culture
    if culture["applies"] and culture["score"] < 7.0:
        add_issue(
            8.0,
            "needs_revision",
            "本地文化适配弱，国内读者代入成本高",
            "补入婚房、财产、医院、家庭关系、职场、小区、监控、转账等本土生活锚点。",
        )
    elif culture["applies"] and culture["score"] < 8.0:
        add_issue(
            8.4,
            "needs_revision",
            "本地生活锚点不足，行文不够贴近国内用户习惯",
            "把冲突落到具体生活账：钱、房、车、婚姻、家庭、单位、证据链和熟人压力。",
        )

    platform_review = review_platform_low_quality(chapter_text, chapter_plan=chapter_plan, input_data=input_data or {})
    gated["platform_low_quality_review"] = platform_review
    if platform_review["risk_level"] == "high":
        add_issue(
            8.0,
            "needs_revision",
            "平台低质风险高：疑似AI粗制、格式混乱、结构异常或空洞水文",
            "删掉报告式/模板式文字，补具体动作、物件、对话、证据链和本章实质推进。",
        )
    elif platform_review["risk_level"] == "medium":
        add_issue(
            8.6,
            "needs_revision",
            "平台低质风险中：需要人工润色节奏和具体性",
            "检查重复句、空泛概念、过长段落和缺少动作对话的位置。",
        )

    original_score = float(gated.get("total_score", 0) or 0)
    capped_score = min([original_score] + [item[0] for item in caps]) if caps else original_score
    gated["total_score"] = round(capped_score, 1)
    gated["verdict"] = _strongest_verdict(str(gated.get("verdict", "publishable")), [item[1] for item in caps], capped_score)
    gated["quality_gate_applied"] = bool(caps)
    return gated


def review_local_culture_fit(
    text: str,
    *,
    bible: dict[str, Any] | None = None,
    input_data: dict[str, Any] | None = None,
) -> dict[str, Any]:
    bible = bible or {}
    input_data = input_data or {}
    track_blob = " ".join(
        str(value)
        for value in (
            input_data.get("track"),
            bible.get("track"),
            bible.get("title"),
            bible.get("logline"),
        )
        if value
    )
    if _is_western_track(track_blob):
        return {
            "applies": False,
            "score": 10.0,
            "reason": "西方/哥伦布/西幻题材跳过本地文化强适配审核。",
            "strong_topics": [],
            "anchors_found": [],
            "warnings": [],
        }

    text_anchors = [term for term in LOCAL_LIFE_ANCHORS if term in text]
    metadata_anchors = [term for term in LOCAL_LIFE_ANCHORS if term in track_blob and term not in text_anchors]
    anchors = text_anchors + metadata_anchors
    strong_topics = [topic for topic in LOCAL_CULTURE_HIGH_FIT_TOPICS if any(part in text or part in track_blob for part in topic.split())]
    translationese = [term for term in TRANSLATIONESE_MARKERS if term in text]

    score = 6.0
    if len(text_anchors) >= 4:
        score = 9.0
    elif len(text_anchors) >= 2:
        score = 8.0
    elif len(text_anchors) == 1:
        score = 7.2

    warnings = []
    if len(text_anchors) < 2:
        warnings.append("正文缺少足够本土生活锚点。")
    if translationese:
        score = min(score, 7.0)
        warnings.append("疑似翻译腔或西式命名混入本土题材。")

    return {
        "applies": True,
        "score": round(score, 1),
        "reason": "审核中文本土题材是否贴近国内读者的生活经验、关系压力和证据链爽点。",
        "strong_topics": strong_topics,
        "anchors_found": anchors[:12],
        "warnings": warnings,
    }


def review_platform_low_quality(
    text: str,
    *,
    chapter_plan: dict[str, Any] | None = None,
    input_data: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Check Fanqie low-quality categories from the 2026-05 governance notice.

    This is a compliance gate, not an evasion tool: it flags content that reads
    like bulk AI output, report formatting, abnormal structure, or hollow filler.
    """
    chapter_plan = chapter_plan or {}
    compact = " ".join(text.split())
    paragraphs = [line.strip() for line in text.splitlines() if line.strip()]
    paragraph_lengths = [len(item) for item in paragraphs]
    repeated_paragraphs = [
        paragraph for paragraph, count in Counter(paragraphs).items() if count > 1 and len(paragraph) >= 8
    ]
    quote_count = text.count("“") + text.count("”") + text.count('"')
    cliche_hits = [phrase for phrase in AI_CLICHE_PHRASES if phrase in text]
    format_hits = [marker for marker in FORMAT_DISORDER_MARKERS if marker in text]
    hollow_hits = [term for term in HOLLOW_WATER_TERMS if term in text]
    concrete_hits = [term for term in PAYOFF_TERMS + LOCAL_LIFE_ANCHORS if term in text]

    issues: list[dict[str, str]] = []
    categories: list[str] = []

    def add(category: str, issue: str, evidence: str, fix: str) -> None:
        if category not in categories:
            categories.append(category)
        issues.append({"category": category, "issue": issue, "evidence": evidence[:120], "fix": fix})

    bullet_lines = sum(1 for paragraph in paragraphs if paragraph.startswith(("-", "*", "1.", "2.", "3.")))
    if format_hits or bullet_lines >= 3:
        add(
            "format_disorder",
            "出现报告/清单/Markdown式格式，不像长网文正文",
            "、".join(format_hits[:5]) or f"bullet_lines={bullet_lines}",
            "改成正常小说段落，只保留人物动作、对话和场景推进。",
        )
    if len(paragraphs) < 4 and len(compact) > 900:
        add(
            "format_disorder",
            "长篇幅缺少正常分段，移动端阅读体验差",
            f"paragraphs={len(paragraphs)}",
            "按动作、对话、反应、证据揭示重新分段。",
        )
    if paragraph_lengths and max(paragraph_lengths) > 420:
        add(
            "format_disorder",
            "单段过长，疑似排版混乱或水文堆叠",
            f"max_paragraph_len={max(paragraph_lengths)}",
            "拆成短段，每段最多承载一个动作或一个对话回合。",
        )

    if repeated_paragraphs or len(cliche_hits) >= 4:
        add(
            "ai_crude_fabrication",
            "重复句或AI腔套话过多，容易被判粗制滥造",
            "、".join((repeated_paragraphs[:2] + cliche_hits[:5]))[:120],
            "删除重复句和套话，改成不可互换的具体动作、物件和人物反应。",
        )

    missing_plan_fields = [
        key
        for key in ("opening_bomb", "local_conflict", "local_payoff", "end_hook")
        if chapter_plan and not str(chapter_plan.get(key, "")).strip()
    ]
    if missing_plan_fields:
        add(
            "abnormal_structure",
            "章节结构字段缺失，容易写成梗概式流水账",
            "、".join(missing_plan_fields),
            "补齐开头冲突、本章矛盾、本章爽点和章末钩子。",
        )
    if chapter_plan and str(chapter_plan.get("local_conflict", "")).strip() == str(chapter_plan.get("local_payoff", "")).strip():
        add(
            "abnormal_structure",
            "本章冲突和本章爽点相同，结构没有推进",
            str(chapter_plan.get("local_conflict", "")),
            "把冲突写成压迫，把爽点写成反击结果。",
        )
    if chapter_plan and any(
        word in str(chapter_plan.get(key, ""))
        for key in ("opening_bomb", "local_conflict", "local_payoff", "end_hook")
        for word in GENERIC_PLAN_WORDS
    ):
        add(
            "abnormal_structure",
            "章节规划含抽象模板词，容易生成套路拼接",
            "generic_plan_words",
            "改成具体人物、动作、证据、场景和损失。",
        )

    if len(compact) > 600 and quote_count < 4 and len(concrete_hits) < 3:
        add(
            "hollow_water",
            "动作、对话、证据链不足，容易变成空洞水文",
            f"quotes={quote_count}, concrete_hits={len(concrete_hits)}",
            "补短对话、当场动作、具体证据、财产/关系/身份变化。",
        )
    if len(hollow_hits) >= 6 and len(concrete_hits) < len(hollow_hits):
        add(
            "hollow_water",
            "抽象概念多于具体信息，可读性弱",
            "、".join(hollow_hits[:8]),
            "把抽象情绪替换成身体反应、物件细节和外部行为。",
        )

    score = 10.0
    score -= 1.2 * len(categories)
    score -= min(1.0, len(issues) * 0.2)
    score = round(max(0.0, score), 1)
    if score < 7.0 or len(categories) >= 3:
        risk = "high"
    elif score < 8.6 or len(categories) >= 2:
        risk = "medium"
    else:
        risk = "low"

    return {
        "score": score,
        "risk_level": risk,
        "categories": categories,
        "issues": issues,
        "metrics": {
            "chars_no_space": count_chars_no_space(text),
            "paragraph_count": len(paragraphs),
            "quote_count": quote_count,
            "repeated_paragraph_count": len(repeated_paragraphs),
            "cliche_hit_count": len(cliche_hits),
            "concrete_hit_count": len(concrete_hits),
        },
    }


def suggest_fanqie_tags(bible: dict[str, Any], input_data: dict[str, Any]) -> list[str]:
    explicit = input_data.get("tags")
    if isinstance(explicit, list) and explicit:
        return [str(tag) for tag in explicit][:8]

    blob = " ".join(str(bible.get(key, "")) for key in ("title", "track", "logline"))
    tags: list[str] = []

    def add(*items: str) -> None:
        for item in items:
            if item and item not in tags:
                tags.append(item)

    track = str(input_data.get("track") or bible.get("track") or "")
    if "columbus" in track or "western" in blob or "西方" in blob:
        add("其他", "打脸逆袭")
        if "狼" in blob or "werewolf" in track:
            add("狼人")
        elif "血" in blob or "vampire" in track:
            add("吸血鬼")
        else:
            add("欧美帮派")
        add("西幻魔法", "爽文")
    else:
        add("其他", "打脸逆袭", "爽文")
        if any(word in blob for word in ("婚", "女友", "未婚妻", "离婚")):
            add("婚恋")
        if any(word in blob for word in ("医院", "病房", "医生")):
            add("医生")
        if any(word in blob for word in ("警", "国际刑警", "特工")):
            add("都市异能")
        add("现代")

    return tags[:8]


def format_publish_line(title: str, tags: list[str], folder: str) -> str:
    return f"{title}-{'/'.join(tags)}-{folder}"


def _has_any(text: str, terms: tuple[str, ...]) -> bool:
    return any(term in text for term in terms)


def _is_western_track(blob: str) -> bool:
    western_terms = ("columbus", "western", "西方", "西幻", "狼人", "吸血鬼", "古堡", "魔法", "欧美")
    return any(term in blob for term in western_terms)


def _short_evidence(text: str) -> str:
    compact = " ".join(text.strip().split())
    if len(compact) <= 120:
        return compact
    return compact[:60] + "..." + compact[-60:]


def _strongest_verdict(current: str, new_verdicts: list[str], score: float) -> str:
    order = {"publishable": 0, "needs_revision": 1, "rewrite": 2}
    verdict = current if current in order else "publishable"
    if score < 7.0:
        verdict = "rewrite"
    elif score < 8.0 and order[verdict] < order["needs_revision"]:
        verdict = "needs_revision"
    for item in new_verdicts:
        if order.get(item, 0) > order.get(verdict, 0):
            verdict = item
    return verdict
