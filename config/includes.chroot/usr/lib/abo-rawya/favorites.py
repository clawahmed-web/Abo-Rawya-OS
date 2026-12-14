DEFAULT_FAVORITES=("Files","Browser","System Settings")
def validate_favorites(value,available=None):
    if not isinstance(value,list):return list(DEFAULT_FAVORITES)
    result=[]
    for item in value:
        if not isinstance(item,str) or not item or len(item)>80 or item in result:continue
        if available is not None and item not in available:continue
        result.append(item)
        if len(result)==6:break
    return result
