"""Conservative metadata helpers. No automated species/location claims are made."""

def metadata_completeness(resource):
    fields = [resource.species, resource.location, resource.programme, resource.activity, resource.photographer, resource.captured_date]
    present = sum(value is not None and value != "" for value in fields)
    return round((present / len(fields)) * 100)


def rights_label(resource):
    return resource.usage_rights or "Unknown"
