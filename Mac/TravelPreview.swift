// Reuse the app's real trajectory planner to render a reproducible preview.
// All scenery is drawn here. No screen recording or user wallpaper is used.
import Cocoa

func showTravel(_ cat:KittenView,_ panel:NSPanel) throws {
    let ctx=CGContext(data:nil,width:1280,height:800,bitsPerComponent:8,bytesPerRow:0,
                      space:CGColorSpaceCreateDeviceRGB(),bitmapInfo:CGImageAlphaInfo.premultipliedLast.rawValue)!
    let file=FileHandle.standardOutput
    let size:CGFloat=300, floor:CGFloat=92
    let origin=CGPoint(x:1100,y:floor)
    let dest=CGPoint(x:458,y:floor)
    let rim=CGRect(x:720,y:floor,width:497,height:390)
    let top=CGPoint(x:rim.minX+0.35*size,y:rim.maxY-Ledge.inset)
    panel.setFrame(CGRect(x:origin.x-size*0.42,y:floor-size*0.11,width:size,height:size),display:false)
    cat.autonomous=false;cat.mirror=false
    PetStyle.mint = !CommandLine.arguments.contains("--orange")
    let box=WindowBox(id:1,pid:1,rect:rim)
    let edge=Ledge(box:box,left:rim.minX+0.25*size,right:rim.maxX-0.25*size,y:top.y)
    func draw(_ name:String,_ point:CGPoint,_ right:Bool,_ pivot:CGFloat,_ grounded:Bool) throws {
        func fill(_ r:CGRect,_ radius:CGFloat,_ color:NSColor){
            ctx.setFillColor(color.cgColor)
            ctx.addPath(CGPath(roundedRect:r,cornerWidth:radius,cornerHeight:radius,transform:nil));ctx.fillPath()
        }
        let bg=CGGradient(colorsSpace:CGColorSpaceCreateDeviceRGB(),
            colors:[NSColor(srgbRed:0.98,green:0.97,blue:0.89,alpha:1).cgColor,
                    NSColor(srgbRed:0.65,green:0.84,blue:0.80,alpha:1).cgColor] as CFArray,locations:[0,1])!
        ctx.drawLinearGradient(bg,start:.zero,end:CGPoint(x:0,y:800),options:[])
        ctx.saveGState()
        ctx.setShadow(offset:CGSize(width:0,height:-8),blur:26,color:NSColor.black.withAlphaComponent(0.15).cgColor)
        fill(rim,18,.white)
        ctx.restoreGState()
        fill(CGRect(x:rim.minX,y:rim.maxY-52,width:rim.width,height:52),16,NSColor(white:0.955,alpha:1))
        for (i,c) in [NSColor.systemRed,.systemYellow,.systemGreen].enumerated(){
            fill(CGRect(x:rim.minX+19+CGFloat(i)*23,y:rim.maxY-32,width:14,height:14),7,c)
        }
        for i in 0..<5 {
            fill(CGRect(x:rim.minX+38,y:rim.maxY-104-36*CGFloat(i),width:[327,385,248,367,201][i],height:12),6,NSColor(white:0.90,alpha:1))
        }
        fill(CGRect(x:0,y:0,width:1280,height:floor),0,NSColor(srgbRed:0.87,green:0.79,blue:0.68,alpha:1))
        fill(CGRect(x:203,y:floor,width:75,height:141),12,.darkGray)
        fill(CGRect(x:208,y:floor+6,width:65,height:129),9,NSColor(srgbRed:0.16,green:0.61,blue:0.69,alpha:1))
        fill(CGRect(x:228,y:floor+125,width:24,height:5),2,.black)
        if grounded {
            ctx.saveGState()
            ctx.setFillColor(NSColor.black.withAlphaComponent(0.10).cgColor)
            ctx.fillEllipse(in:CGRect(x:point.x-76,y:point.y-6,width:152,height:12))
            ctx.restoreGState()
        }
        let src=CGImageSourceCreateWithURL(PetStyle.image(name)! as CFURL,nil)!
        let image=CGImageSourceCreateImageAtIndex(src,0,nil)!
        ctx.saveGState()
        ctx.translateBy(x:point.x-size*pivot+(right ? size : 0),y:point.y-size*0.11)
        ctx.scaleBy(x:right ? -1 : 1,y:1)
        ctx.draw(image,in:CGRect(x:0,y:0,width:size,height:size))
        ctx.restoreGState()
        try file.write(contentsOf:Data(bytesNoCopy:ctx.data!,count:1280*800*4,deallocator:.none))
    }
    func trip() throws{
        for f in cat.journey!.frames {try autoreleasepool{try draw(f.name,f.at,f.right,f.pivot,f.supported)}}
        cat.journey=nil
    }
    func rest(_ action:Action,_ point:CGPoint,_ right:Bool,_ seconds:CGFloat) throws{
        for f in 0..<Int(60*seconds) {
            let n=Int(CGFloat(f)*25/60)
            try autoreleasepool{try draw(action.frame(n%action.length),point,right,right ? 0.58:0.42,true)}
        }
    }
    cat.travel(to:dest,along:nil,pose:.call,faceRight:false)
    try trip()
    try rest(.call,dest,false,4.64)
    panel.setFrameOrigin(CGPoint(x:dest.x-0.42*size,y:floor-0.11*size))
    cat.travel(to:top,along:edge.path,edge:edge,pose:.idle,faceRight:true)
    try trip()
    try rest(.idle,top,true,1.2)
}
