"""Pure geometry for the top-centred companion home."""
def home_rect(x,y,width,height,fraction=0.5,collapsed=False,top_inset=0):
    if type(width) is not int or type(height) is not int or min(width,height)<=0:
        raise ValueError("Invalid screen geometry")
    fraction=max(.3,min(.75,float(fraction)))
    w=min(width,max(min(width,320),round(width*fraction)))
    h=min(height,48 if collapsed else 184)
    margin=min(8,max(0,height-h))
    # top_inset keeps the home below the top bubble; never push it off-screen.
    margin=min(max(margin,int(top_inset)),max(0,height-h))
    return (x+(width-w)//2,y+margin,w,h)
