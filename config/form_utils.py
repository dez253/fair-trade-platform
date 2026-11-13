"""Shared helpers for Django forms (Bootstrap 5 integration)."""


def bootstrapize(form):
    """Give every widget a sensible Bootstrap 5 class unless it has one."""
    from django import forms

    special = {
        forms.CheckboxInput: "form-check-input",
        forms.SelectMultiple: "form-select",
        forms.Select: "form-select",
        forms.CheckboxSelectMultiple: "form-check-input",
    }
    for field in form.fields.values():
        widget = field.widget
        if "class" in widget.attrs:
            continue
        for widget_type, css in special.items():
            if isinstance(widget, widget_type):
                widget.attrs["class"] = css
                break
        else:
            widget.attrs["class"] = "form-control"
