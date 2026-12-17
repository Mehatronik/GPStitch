"""Bundled Viofo templates can be installed without replacing user edits."""

from importlib.resources import files

from gpstitch.services.template_service import TemplateService
from gpstitch.services.xml_converter import xml_converter


def test_bundled_templates_install_with_canvas_metadata(tmp_path):
    service = TemplateService(tmp_path)
    service.install_bundled_templates()
    assert {t.name for t in service.list_templates()} == {
        "Viofo_Template",
        "Viofo_Grad_Alt_Template",
        "Viofo_TripTime_Only_Template",
    }
    for name in ["Viofo_Template", "Viofo_Grad_Alt_Template"]:
        layout = service.load_template(name)
        assert (layout.canvas.width, layout.canvas.height) == (2560, 1440)
        assert xml_converter.xml_to_layout(xml_converter.layout_to_xml(layout)).widgets
    time_layout = service.load_template("Viofo_TripTime_Only_Template")
    assert (time_layout.canvas.width, time_layout.canvas.height) == (2556, 1370)
    assert any(widget.type == "elapsed_time" for widget in time_layout.widgets)


def test_bundled_templates_preserve_user_edits_and_deletions(tmp_path):
    service = TemplateService(tmp_path)
    existing = tmp_path / "Viofo_Template.xml"
    existing.write_text("<layout />", encoding="utf-8")
    service.install_bundled_templates()
    assert existing.read_text(encoding="utf-8") == "<layout />"
    assert not (tmp_path / "Viofo_Template.json").exists()
    service.delete_template("Viofo_Grad_Alt_Template")
    service.install_bundled_templates()
    assert not service.template_exists("Viofo_Grad_Alt_Template")


def test_packaged_templates_have_no_machine_specific_paths():
    for item in files("gpstitch").joinpath("templates").iterdir():
        if item.name.endswith(".xml"):
            content = item.read_text(encoding="utf-8")
            assert "C:\\" not in content
            assert xml_converter.xml_to_layout(content).widgets
