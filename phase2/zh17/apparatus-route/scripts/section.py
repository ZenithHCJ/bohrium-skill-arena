"""Editable sectional insets. Coordinates are schematic. Dimensions are supplied labels."""
def panels(config,W,svg,rect,box,text,line,sub,require):
    margin=32
    total=W-2*margin
    x=margin
    for i,(kind,fields,region) in enumerate(config):
        width=(total-24)*(.34 if kind=='housing' else .66) if len(config)==2 else total
        require(width>=425 and (kind!='axial' or width>=640),'Use more columns for the inset')
        parent='inset-'+str(i)
        y=74
        g=sub(svg,'g',id=parent)
        ink='#19394D';teal='#086F6A';bg='#F1F6F8';blue='#195C90';amber='#AB4A17'
        rect(g,x,y,width,264,bg)
        box(parent,x,y,width,264,'rounded=0;strokeColor=none;fillColor='+bg+';')
        count=0
        def key():
            nonlocal count
            count+=1
            return parent+'-obj'+str(count)
        def block(u,v,w,h,c):
            rect(g,x+u,y+v,w,h,c)
            box(key(),u,v,w,h,'strokeColor=none;fillColor='+c+';',parent=parent)
        def label(u,v,t,c=ink,size=16,cap=None):
            text(key(),g,x+u,y+v,t,size,True,c,parent,x,y,cap or width-u-8)
        def dimension(a,b,v,t):
            block(a,v,b-a,1.6,ink)
            for z in (a,b):block(z-1,v-7,2,14,ink)
            label((a+b)/2-65,v+18,t,ink,15,180)
        label(16,20,fields[0],blue,19)
        if kind=='housing':
            _,upper,shell,inner=fields
            block(18,42,width-36,201,ink)
            block(22,46,width-44,63,'#D4E8FA')
            label(38,76,upper,blue,17,width-78)
            block(22,113,width-44,126,'#F4DBC4')
            label(38,131,shell,amber,16,width-78)
            block(45,149,width-90,74,'#FFFFFF')
            label(60,185,inner,teal,17,width-112)
        else:
            _,terminal,body,center,gap,span,support=fields
            mid=width/2
            left=36;right=width-left
            block(left-8,171,right-left+16,10,'#718698')
            for sign in [-1,1]:
                def band(a,b,v,h,c):
                    block(mid+a if sign==1 else mid-b,v,b-a,h,c)
                end=mid-left
                band(42,end*.54,101,67,teal)
                band(end*.54,end-7,111,47,blue)
                band(end-7,end,92,79,ink)
                band(37,42,97,74,ink)
                label(mid+sign*end*.77-50,134,terminal,'#FFFFFF',15,102)
                label(mid+sign*(end*.27+21)-49,134,body,'#FFFFFF',15,100)
            block(mid-5,84,10,88,amber)
            block(mid-2,63,3,27,amber)
            label(mid-80,51,center,amber,16,190)
            block(mid-37,84,74,2,ink)
            for u in [mid-37,mid+37]:block(u-1,79,2,18,ink)
            block(mid+37,84,69,2,ink)
            label(mid+112,84,gap,ink,15,mid-120)
            for u in [left,right]:block(u-1,181,2,31,ink)
            dimension(left,right,206,span)
            label(22,244,support,ink,15,width-35)
        x+=width+24
