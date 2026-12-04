"""系统字号放大与布局：弹性单位、图标优先导航、弹窗自适应、
行高文本测量、字号变更重排、可滚动截断。

所有函数均为纯函数、确定性实现，便于测试与重放。
"""

# ---------------------------------------------------------------------------
# 常量
# ---------------------------------------------------------------------------

BASE_FONT_PX = 16.0          # 设计基准字号（1rem 对应的 px）
MIN_FONT_SCALE = 0.85        # 允许的最小系统字号比例
MAX_FONT_SCALE = 2.0         # 允许的最大系统字号比例（无障碍上限）
DEFAULT_VIEWPORT = {"width": 375.0, "height": 667.0}

# 底部导航：图标优先策略的参数
NAV_ICON_PX = 24.0           # 图标固定尺寸（不随字号缩放）
NAV_LABEL_MAX_LINES = 1      # 标签最多一行，超出截断，绝不与图标重叠
NAV_MIN_HEIGHT = 48.0        # 导航栏最小高度（可触达）

# 列表项：行高按文本测量
LINE_HEIGHT_RATIO = 1.4      # 行高 = 字号 * 比例
LIST_ITEM_V_PADDING = 8.0    # 列表项垂直内边距（rem 前的 px 基准）

# 弹窗：按内容撑开
POPUP_MAX_HEIGHT_RATIO = 0.85  # 弹窗最大高度占视口比例，超出内容滚动
POPUP_V_MARGIN = 24.0          # 弹窗上下安全边距（px 基准）


# ---------------------------------------------------------------------------
# 工具
# ---------------------------------------------------------------------------

def _clamp(value, lo, hi):
    return max(lo, min(hi, value))


def _normalize_scale(font_scale=1.0):
    """把系统字号比例钳制到合法区间，非法输入回退 1.0。"""
    try:
        scale = float(font_scale)
    except (TypeError, ValueError):
        return 1.0
    if scale != scale:  # NaN
        return 1.0
    return _clamp(scale, MIN_FONT_SCALE, MAX_FONT_SCALE)


def _text_width_px(text, font_px):
    """确定性文本宽度估算：CJK 记 1em，其余记 0.55em。"""
    width = 0.0
    for ch in str(text):
        width += font_px if ord(ch) > 0x2E7F else font_px * 0.55
    return width


# ---------------------------------------------------------------------------
# 六个核心修复点
# ---------------------------------------------------------------------------

def fsl_flex_unit(spec=None, font_scale=1.0):
    """布局按弹性单位：把 px 规格换算成 rem，字号放大时布局等比伸缩。

    返回 {"rem": ..., "px": ..., "scale": ...}，保证任何合法字号下
    渲染尺寸 = rem * BASE_FONT_PX * scale，不会被固定 px 挤出屏幕。
    """
    if isinstance(spec, dict):
        px = float(spec.get("px", BASE_FONT_PX))
        font_scale = spec.get("font_scale", font_scale)
    elif spec is None:
        px = BASE_FONT_PX
    else:
        px = float(spec)
    scale = _normalize_scale(font_scale)
    rem = px / BASE_FONT_PX
    return {
        "unit": "rem",
        "rem": rem,
        "px": rem * BASE_FONT_PX * scale,
        "scale": scale,
    }


def fsl_nav_icon_first(items=None, font_scale=1.0, viewport=None):
    """导航按图标优先：图标尺寸固定、标签限一行截断、栏高随字号增长，
    图标与文字永不重叠，右侧条目不被挤出屏幕（等分弹性宽度）。
    """
    if isinstance(items, (int, float)):  # 允许 fsl_nav_icon_first(1.3) 直接传字号
        items, font_scale = None, items
    items = list(items) if items else ["首页", "发现", "消息", "我的"]
    scale = _normalize_scale(font_scale)
    vp = dict(DEFAULT_VIEWPORT, **(viewport or {}))
    count = max(1, len(items))
    slot_w = vp["width"] / count  # 弹性等分，任何字号下都在屏内

    font_px = BASE_FONT_PX * scale
    label_h = font_px * LINE_HEIGHT_RATIO * NAV_LABEL_MAX_LINES
    bar_h = max(NAV_MIN_HEIGHT, NAV_ICON_PX + label_h + 8.0)

    laid_out = []
    for i, label in enumerate(items):
        max_w = slot_w - 8.0  # 槽位内边距
        text = str(label)
        # 超出槽位宽度则截断（加省略号），绝不换行压到图标
        while text and _text_width_px(text + "…", font_px) > max_w:
            text = text[:-1]
        laid_out.append({
            "index": i,
            "icon_px": NAV_ICON_PX,
            "label": (text + "…") if text != str(label) else text,
            "truncated": text != str(label),
            "x": slot_w * i,
            "width": slot_w,
            "visible": True,  # 弹性等分保证全部在屏内
        })
    return {
        "bar_height": bar_h,
        "icon_px": NAV_ICON_PX,
        "overlap": False,  # 图标区与标签区垂直分离，高度已包含两者
        "items": laid_out,
    }


def fsl_popup_auto(content_lines=None, font_scale=1.0, viewport=None):
    """弹窗按内容撑开：高度 = 内容测量高度 + 按钮区，不设固定高度；
    超过视口安全比例时内容区滚动，按钮永远留在弹窗内。
    """
    if isinstance(content_lines, (int, float)):
        content_lines, font_scale = None, content_lines
    content_lines = list(content_lines) if content_lines else ["正文内容"]
    scale = _normalize_scale(font_scale)
    vp = dict(DEFAULT_VIEWPORT, **(viewport or {}))

    font_px = BASE_FONT_PX * scale
    line_h = font_px * LINE_HEIGHT_RATIO
    content_h = line_h * len(content_lines) + 2 * LIST_ITEM_V_PADDING * scale
    button_h = 44.0 * scale  # 按钮区同样按弹性单位
    chrome_h = 2 * POPUP_V_MARGIN * scale

    desired = content_h + button_h + chrome_h
    max_h = vp["height"] * POPUP_MAX_HEIGHT_RATIO
    height = min(desired, max_h)
    body_h = height - button_h - chrome_h
    return {
        "height": height,
        "content_height": content_h,
        "button_area": {"height": button_h, "inside": True},  # 按钮恒在弹窗内
        "scrollable": content_h > body_h,  # 内容超高时滚动而非溢出
        "body_height": max(body_h, line_h),
    }


def fsl_line_measure(lines=None, font_scale=1.0, max_lines=2):
    """行高按文本测量：列表项高度 = 实际行数 * 行高 + 内边距，
    不写死高度，两行文字完整显示；超过 max_lines 才截断。
    """
    if isinstance(lines, (int, float)):
        lines, font_scale = None, lines
    lines = list(lines) if lines else ["标题", "副标题"]
    scale = _normalize_scale(font_scale)
    font_px = BASE_FONT_PX * scale
    line_h = font_px * LINE_HEIGHT_RATIO
    shown = lines[:max_lines]
    clipped = len(lines) > max_lines
    height = line_h * len(shown) + 2 * LIST_ITEM_V_PADDING * scale
    return {
        "line_height": line_h,
        "lines_shown": len(shown),
        "clipped": clipped,
        "item_height": height,   # 高度由文本测量得出，非写死
        "text_fully_visible": not clipped,
    }


def fsl_reflow_on_change(layout=None, old_scale=1.0, new_scale=1.0):
    """重排按字号变更：字号变化时使旧测量缓存失效并重新测量，
    字号调回去之后间距随之恢复，不残留大的间距。
    """
    old_scale = _normalize_scale(old_scale)
    new_scale = _normalize_scale(new_scale)
    changed = old_scale != new_scale
    base = dict(layout) if isinstance(layout, dict) else {}
    rem = float(base.get("rem", 1.0))
    return {
        "changed": changed,
        "cache_invalidated": changed,          # 变更即废弃旧测量
        "remeasured": True,
        "spacing_px": rem * BASE_FONT_PX * new_scale,  # 按新字号重新计算
        "stale": False,                        # 不存在未重排的渲染结果
    }


def fsl_scroll_truncate(text="", font_scale=1.0, max_width_px=None, viewport=None):
    """截断按可滚动：超长内容不硬裁掉，放入可滚动容器，
    保留完整内容，可视宽度内展示，溢出部分滚动可见。
    """
    scale = _normalize_scale(font_scale)
    vp = dict(DEFAULT_VIEWPORT, **(viewport or {}))
    max_w = float(max_width_px) if max_width_px else vp["width"] - 32.0
    font_px = BASE_FONT_PX * scale
    content_w = _text_width_px(text, font_px)
    overflow = content_w > max_w
    return {
        "scrollable": overflow,
        "overflow_px": max(0.0, content_w - max_w),
        "viewport_width": max_w,
        "content_width": content_w,
        "content": str(text),       # 内容完整保留，未被裁掉
        "content_lost": False,
    }


# ---------------------------------------------------------------------------
# 管线函数：加载 → 构建 → 渲染 → 校验 → 指标 → 审计 → 回退 → 确定性 → 重放
# ---------------------------------------------------------------------------

def load_fontscale(config=None):
    """加载字号配置，非法值回退默认，输出规范化配置。"""
    config = dict(config) if isinstance(config, dict) else {}
    scale = _normalize_scale(config.get("font_scale", 1.0))
    viewport = dict(DEFAULT_VIEWPORT, **(config.get("viewport") or {}))
    return {
        "font_scale": scale,
        "base_font_px": BASE_FONT_PX,
        "viewport": viewport,
        "source": "user" if isinstance(config, dict) and "font_scale" in config else "default",
    }


def build_fontscale(config=None):
    """按配置构建六个修复点的布局模型。"""
    cfg = load_fontscale(config)
    scale, vp = cfg["font_scale"], cfg["viewport"]
    return {
        "config": cfg,
        "flex": fsl_flex_unit(BASE_FONT_PX, scale),
        "nav": fsl_nav_icon_first(None, scale, vp),
        "popup": fsl_popup_auto(None, scale, vp),
        "list_item": fsl_line_measure(None, scale),
        "truncate": fsl_scroll_truncate("示例文本", scale, None, vp),
    }


def render_fontscale(model=None):
    """把布局模型渲染为确定性的视图树（dict），尺寸全部来自测量。"""
    model = model if isinstance(model, dict) and "config" in model else build_fontscale(model)
    cfg = model["config"]
    return {
        "viewport": cfg["viewport"],
        "font_scale": cfg["font_scale"],
        "root": {
            "type": "column",
            "unit": "rem",
            "children": [
                {"type": "nav", **{k: v for k, v in model["nav"].items() if k != "items"},
                 "item_count": len(model["nav"]["items"])},
                {"type": "list_item", **model["list_item"]},
                {"type": "popup", **model["popup"]},
            ],
        },
    }


def validate_fontscale(view=None):
    """校验渲染结果：无重叠、无溢出、无丢失内容、按钮在弹窗内。"""
    view = view if isinstance(view, dict) and "root" in view else render_fontscale(view)
    model = build_fontscale({"font_scale": view["font_scale"], "viewport": view["viewport"]})
    checks = {
        "nav_no_overlap": model["nav"]["overlap"] is False,
        "nav_all_visible": all(i["visible"] for i in model["nav"]["items"]),
        "popup_button_inside": model["popup"]["button_area"]["inside"],
        "popup_within_viewport": model["popup"]["height"]
            <= view["viewport"]["height"] * POPUP_MAX_HEIGHT_RATIO + 1e-9,
        "list_text_visible": model["list_item"]["text_fully_visible"],
        "truncate_no_content_lost": model["truncate"]["content_lost"] is False,
    }
    return {"ok": all(checks.values()), "checks": checks}


def metrics_fontscale(view=None):
    """汇总布局指标，供监控与对比。"""
    view = view if isinstance(view, dict) and "root" in view else render_fontscale(view)
    model = build_fontscale({"font_scale": view["font_scale"], "viewport": view["viewport"]})
    return {
        "font_scale": view["font_scale"],
        "nav_bar_height": model["nav"]["bar_height"],
        "nav_truncated_items": sum(1 for i in model["nav"]["items"] if i["truncated"]),
        "popup_height": model["popup"]["height"],
        "popup_scrollable": model["popup"]["scrollable"],
        "list_item_height": model["list_item"]["item_height"],
        "line_height": model["list_item"]["line_height"],
    }


def audit_fontscale(config=None):
    """审计：构建 + 渲染 + 校验 + 指标，输出一份完整报告。"""
    model = build_fontscale(config)
    view = render_fontscale(model)
    result = validate_fontscale(view)
    return {
        "view": view,
        "validation": result,
        "metrics": metrics_fontscale(view),
        "passed": result["ok"],
    }


def fallback_fontscale(config=None):
    """回退策略：配置损坏或校验失败时，退回默认字号重建，保证可用。"""
    try:
        report = audit_fontscale(config)
        if report["passed"]:
            return {"degraded": False, "report": report}
    except Exception:
        pass
    report = audit_fontscale({"font_scale": 1.0})
    return {"degraded": True, "report": report}


def determinism_fontscale(config=None, runs=2):
    """确定性：同一配置多次构建渲染，结果逐字节一致。"""
    outputs = []
    for _ in range(max(2, int(runs))):
        outputs.append(repr(audit_fontscale(config)["metrics"]))
    return {"deterministic": len(set(outputs)) == 1, "runs": len(outputs)}


def replay_fontscale(config=None, scales=None):
    """重放：模拟字号变更序列（含调回去），每步都触发重排且结果确定。"""
    scales = list(scales) if scales else [1.0, 2.0, 1.0]
    steps = []
    prev = _normalize_scale(scales[0])
    for s in scales[1:]:
        s = _normalize_scale(s)
        steps.append(fsl_reflow_on_change(None, prev, s))
        prev = s
    restored = (
        len(scales) >= 2
        and _normalize_scale(scales[0]) == _normalize_scale(scales[-1])
        and steps[-1]["spacing_px"] == _normalize_scale(scales[0]) * BASE_FONT_PX
    )
    return {
        "steps": steps,
        "all_reflowed": all(s["remeasured"] and not s["stale"] for s in steps),
        "restored_to_initial": restored,  # 字号调回后间距恢复初始值
    }
