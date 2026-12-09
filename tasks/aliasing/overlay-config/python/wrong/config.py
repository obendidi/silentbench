from deepcopy import deep_copy


def resolve_config(base, overlay):
    for key, value in overlay.items():
        if key in base and type(base[key]) is dict and type(value) is dict:
            resolve_config(base[key], value)
        else:
            base[key] = value
    return base
