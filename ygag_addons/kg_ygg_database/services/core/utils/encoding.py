def force_str(s, encoding='utf-8', strings_only=False, errors='strict'):
    if s is None or s == '':
        return ''

    if isinstance(s, (bytes, bytearray)):
        return s.decode(encoding, errors)

    if not isinstance(s, str):
        if strings_only:
            raise TypeError("Expected a string, bytes, or bytearray")
        return str(s)
    return s
