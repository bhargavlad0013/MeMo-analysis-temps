from ixmem.report.diagnostics import template_key


def test_template_key_masks_entity_names():
    cases = {
        "Q: What is the alma mater of Zeis Tro? A:": "Q: What is the alma mater of X? A:",
        "Q: Name the university where Pur Styth studied. A:": "Q: Name the university where X studied. A:",
        "Q: At which company is Ye Wou employed? A:": "Q: At which company is X employed? A:",
    }
    for prompt, key in cases.items():
        assert template_key(prompt) == key
