from deepcopy import deep_copy


def resolve_config(base, overlay):
    def merge(left, right):
        if type(left) is dict and type(right) is dict:
            out = deep_copy(left)
            for key, value in right.items():
                if key in out and type(out[key]) is dict and type(value) is dict:
                    out[key] = merge(out[key], value)
                elif key in out and type(out[key]) is list and type(value) is list:
                    out[key] = list(out[key]) + deep_copy(value)
                else:
                    out[key] = deep_copy(value)
            return out
        return deep_copy(right)

    return merge(base, overlay)


def resolve_config_with_defaults(base, overlay, defaults):
    return resolve_config(resolve_config(base, defaults), overlay)
