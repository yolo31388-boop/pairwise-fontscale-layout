import pytest
import web.fontscale as mod

CASES = [
    ("fsl_flex_unit", (1,)),
    ("fsl_nav_icon_first", (1,)),
    ("fsl_popup_auto", (1,)),
    ("fsl_line_measure", (1,)),
    ("fsl_reflow_on_change", (1,)),
    ("fsl_scroll_truncate", (1,)),
    ("load_fontscale", (1,)),
    ("build_fontscale", (1,)),
    ("render_fontscale", (1,)),
    ("validate_fontscale", (1,)),
    ("metrics_fontscale", (1,)),
    ("audit_fontscale", (1,)),
    ("fallback_fontscale", (1,)),
    ("determinism_fontscale", (1,)),
    ("replay_fontscale", (1,)),
]

@pytest.mark.parametrize("fn_name,args", CASES)
def test_contract(fn_name, args):
    fn = getattr(mod, fn_name)
    assert fn(*args) is not None
