import Cocoa
import CryptoKit
import UniformTypeIdentifiers

struct ObjectMask: Codable {
    let label: String
    let kind: Int
    let confidence: Double
    let reason:String?
    let paths: [[[CGFloat]]]
    var source:String? = nil
}
struct Perch: Codable {
    let index: Int
    let left,right,y,landing: CGFloat
    var route:WalkShape? = nil
}
struct World: Decodable {
    let width,height,size,share: CGFloat
    let scene,rawScene: String
    var objects: [ObjectMask]
    let proximity:[[UInt8]]
    let bands:[Perch]
    var spots: [Perch]
    let ms,peak: Int
}
struct VisionResult {
    var map: World
    let cacheKey:String
    let heat: Data
    let cached: Bool
    let elapsed: Int
}
struct VisionFailure: LocalizedError {
    let errorDescription: String?
    init(_ reason:String){errorDescription=reason}
}

// All inputs use the same top-left coordinate system in the analyzer, canvas and placement code.
enum Analyzer {
    static let resources=Bundle.main.resourceURL!.appendingPathComponent("Vision")
    static let files=FileManager.default
    static let cache=files.urls(for:.cachesDirectory,in:.userDomainMask)[0]
        .appendingPathComponent("local.cat.pirog/worlds")
    static func read(_ url:URL, screen:NSScreen?) throws -> NSBitmapImageRep {
        let opts:[CFString:Any]=[kCGImageSourceCreateThumbnailFromImageAlways:true,
            kCGImageSourceCreateThumbnailWithTransform:true,kCGImageSourceThumbnailMaxPixelSize:2400]
        guard let source=CGImageSourceCreateWithURL(url as CFURL,nil),
              let image=CGImageSourceCreateThumbnailAtIndex(source,0,opts as CFDictionary) else {
            throw VisionFailure(L("Не удалось прочитать обои. Выберите статичную фотографию через «Открыть»."))
        }
        let w=CGFloat(image.width),h=CGFloat(image.height)
        let target=screen?.frame.size ?? NSSize(width:w,height:h)
        let scale=1440/max(target.width,target.height)
        let size=NSSize(width:max(1,round(scale*target.width)),height:max(1,round(scale*target.height)))
        guard min(size.width,size.height)>=120,
              let context=CGContext(data:nil,width:Int(size.width),height:Int(size.height),
                bitsPerComponent:8,bytesPerRow:0,space:CGColorSpaceCreateDeviceRGB(),
                bitmapInfo:CGImageAlphaInfo.premultipliedLast.rawValue) else {
            throw VisionFailure(L("Слишком узкое изображение."))
        }
        var rect=CGRect(origin:.zero,size:size)
        context.setFillColor(NSColor.black.cgColor)
        if let monitor=screen {
            let settings=NSWorkspace.shared.desktopImageOptions(for:monitor)
            let mode=(settings?[.imageScaling] as? NSNumber)?.uintValue ?? NSImageScaling.scaleProportionallyUpOrDown.rawValue
            let fill=settings?[.allowClipping] as? Bool ?? true
            if let bg=settings?[.fillColor] as? NSColor {context.setFillColor(bg.cgColor)}
            if mode != NSImageScaling.scaleAxesIndependently.rawValue {
                var factor=fill ? max(size.width/w,size.height/h) : min(size.width/w,size.height/h)
                if mode==NSImageScaling.scaleNone.rawValue {
                    factor=scale*CGFloat(CGImageSourceCopyPropertiesAtIndex(source,0,nil).flatMap{($0 as NSDictionary)[kCGImagePropertyPixelWidth] as? Int} ?? image.width)/w/monitor.backingScaleFactor
                }
                rect=CGRect(x:(size.width-w*factor)/2,y:(size.height-h*factor)/2,width:w*factor,height:h*factor)
            }
        }
        context.fill(CGRect(origin:.zero,size:size))
        context.interpolationQuality = .high
        context.draw(image,in:rect)
        return NSBitmapImageRep(cgImage:context.makeImage()!)
    }
    static func analyze(_ png:Data,size:Int,refresh:Bool=false) throws -> VisionResult {
        let start=Date()
        var hash=SHA256()
        hash.update(data:Data("pirog-world-4-\(size)".utf8))
        hash.update(data:png)
        let id=hash.finalize().map{String(format:"%02x",$0)}.joined()
        let folder=cache.appendingPathComponent(id)
        func result(_ url:URL,hit:Bool)throws->VisionResult {
            let data=try Data(contentsOf:url.appendingPathComponent("world.json"))
            let world=try JSONDecoder().decode(World.self,from:data)
            let depth=try Data(contentsOf:url.appendingPathComponent("depth.png"))
            return VisionResult(map:world,cacheKey:id,heat:depth,cached:hit,elapsed:Int(Date().timeIntervalSince(start)*1000))
        }
        let version=folder.appendingPathComponent("object-v3")
        if !refresh,files.fileExists(atPath:version.path),let cached=try? result(folder,hit:true){return cached}
        let work=files.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        try files.createDirectory(at:work,withIntermediateDirectories:true,attributes:[.posixPermissions:0o700])
        defer {try? files.removeItem(at:work)}
        let picture=work.appendingPathComponent("source.png")
        try png.write(to:picture)
        let process=Process()
        process.executableURL=resources.appendingPathComponent("PepepetVision/PepepetVision")
        process.arguments=[resources.path,picture.path,work.path,String(size)]
        process.standardOutput=FileHandle.nullDevice
        try process.run()
        process.waitUntilExit()
        guard process.terminationStatus==0 else {
            throw VisionFailure(L("Анализатор завершился с кодом")+" "+String(process.terminationStatus)+". "+L("Попробуйте другой файл."))
        }
        let value=try result(work,hit:false)
        // Never put the input image in the persistent cache.
        try files.removeItem(at:picture)
        try? files.createDirectory(at:cache,withIntermediateDirectories:true)
        try Data().write(to:work.appendingPathComponent("object-v3"))
        if files.fileExists(atPath:folder.path){
            try? files.copyItem(at:folder.appendingPathComponent("tags.json"),to:work.appendingPathComponent("tags.json"))
            if !refresh {try? files.copyItem(at:folder.appendingPathComponent("walk.json"),to:work.appendingPathComponent("walk.json"))}
            try? files.removeItem(at:folder)
        }
        try? files.moveItem(at:work,to:folder)
        if let entries=try? files.contentsOfDirectory(at:cache,includingPropertiesForKeys:[.creationDateKey]) {
            let ordered=entries.sorted{a,b in
                func date(_ u:URL)->Date {(try? u.resourceValues(forKeys:[.creationDateKey]).creationDate) ?? .distantPast}
                return date(a)>date(b)
            }
            for old in ordered.dropFirst(12) where old.lastPathComponent.count==64 {try? files.removeItem(at:old)}
        }
        return value
    }
}

let mint=NSColor(srgbRed:0.14,green:0.92,blue:0.66,alpha:1)
let palette:[NSColor]=[.systemCyan,.systemOrange,.systemPink,.systemYellow,.systemPurple,.systemBlue,.systemMint,.systemRed]
func tint(_ i:Int)->NSColor {palette[i % palette.count]}

final class MapView:NSView {
    override var isFlipped:Bool { true }
    var photo:NSImage?
    var heat:NSImage?
    var map:World?
    var selected=0
    var manual=false {didSet {window?.invalidateCursorRects(for:self);needsDisplay=true}}
    var onTags:(()->Void)?
    var onMasks:(()->Void)?
    var onReveal:(()->Void)?
    var onMessage:((String)->Void)?
    var showMasks=false
    var showLines=true
    var showDepth=false
    var showCat=true
    var onSelect:(()->Void)?
    var down:NSPoint?
    var stroke=[CGPoint]()
    var drawArea=false
    var preview="Sit"
    var overridePoint:CGPoint?
    var drawingRect:CGRect {
        guard let pic=photo else {return bounds}
        let scale=min(bounds.width/pic.size.width,bounds.height/pic.size.height)
        let w=pic.size.width*scale,h=pic.size.height*scale
        return CGRect(x:bounds.midX-w/2,y:bounds.midY-h/2,width:w,height:h)
    }
    var current:Perch? {
        guard let world=map,world.spots.indices.contains(selected) else{return nil}
        return world.spots[selected]
    }
    func badge(_ index:Int)->(CGRect,NSAttributedString) {
        let world=map!,spot=world.spots[index],r=drawingRect
        let scale=r.width/world.width
        let name=spot.name(in:world)
        let text=NSAttributedString(string:"\(index+1)  ·  \(name)",attributes:[
            .font:NSFont.systemFont(ofSize:12,weight:.semibold),
            .foregroundColor:index==selected ? NSColor.black : NSColor.white])
        let width=ceil(text.size().width)+22
        let anchor=index==selected ? overridePoint ?? spot.anchor : spot.anchor
        let cx=r.minX+anchor.x*scale
        let cy=r.minY+anchor.y*scale
        let low=cy+38>r.maxY
        var x=cx-width/2
        if low && selected==index && showCat {
            x=cx+world.size*scale*0.48
            if x+width>r.maxX {x=cx-world.size*scale*0.48-width}
        }
        return (CGRect(x:min(r.maxX-width-2,max(r.minX+2,x)),y:low ? cy-36 : cy+10,width:width,height:25),text)
    }
    override func resetCursorRects(){
        super.resetCursorRects()
        guard let world=map else{return}
        if manual || world.spots.isEmpty {addCursorRect(drawingRect,cursor:.crosshair)}
        else if showLines {
            for i in world.spots.indices {addCursorRect(badge(i).0,cursor:.pointingHand)}
        }
    }
    func pick(_ i:Int){
        manual=false;drawArea=false
        selected=i
        overridePoint=nil
        needsDisplay=true
        onSelect?()
    }
    override func mouseDown(with event:NSEvent){
        let p=convert(event.locationInWindow,from:nil)
        if drawingRect.contains(p) {down=p;stroke=[p]}
    }
    override func mouseDragged(with event:NSEvent){
        guard down != nil else{return}
        let p=convert(event.locationInWindow,from:nil)
        if let last=stroke.last,last.distance(p)>2 {stroke.append(p)}
        needsDisplay=true
    }
    func closes(_ points:[CGPoint])->Bool {
        guard points.count>2 else{return false}
        return drawArea || (points[0].distance(points.last!)<15 && WalkShape(points:points,area:false).length>65)
    }
    override func mouseUp(with event:NSEvent){
        defer {down=nil;stroke=[];needsDisplay=true}
        guard let first=down,let world=map else{return}
        let end=convert(event.locationInWindow,from:nil)
        if stroke.last != end {stroke.append(end)}
        let r=drawingRect,s=r.width/world.width
        let drawing=stroke.contains{$0.distance(first)>6}
        let pad=world.size*0.21
        func local(_ p:CGPoint)->CGPoint {
            CGPoint(x:(p.x-r.minX)/s,y:(p.y-r.minY)/s)
        }
        if manual || world.spots.isEmpty || drawing {
            let points=stroke.map(local)
            guard points.allSatisfy({$0.y>=world.size*0.73 && $0.y<=world.height &&
                                     $0.x>=pad && $0.x<=world.width-pad}) else{
                onMessage?(L("Кот не помещается. Оставьте место для головы сверху и немного отступите от края."))
                return
            }
            var route:WalkShape?
            var center=points[0]
            if drawing {
                let closed=closes(stroke)
                let shape=WalkShape(points:points,area:closed)
                if drawArea && !closed {
                    onMessage?(L("Обведите область вокруг места прогулки."))
                    return
                }
                if closed {
                    guard let inside=shape.interior() else{
                        onMessage?(L("Не удалось найти место внутри контура. Обведите область шире."))
                        return
                    }
                    center=inside
                } else {center=shape.at(shape.length/2)}
                route=shape
            } else if drawArea {
                onMessage?(L("Удерживая кнопку мыши, обведите зону. Контур замкнётся при отпускании."))
                return
            }
            let spot=Perch(index:-1,left:points.map{$0.x}.min()!-pad,
                           right:points.map{$0.x}.max()!+pad,y:center.y,landing:center.x,route:route)
            if !showLines {showLines=true;onReveal?()}
            map!.spots.removeAll{$0.index == -1}
            map!.spots.append(spot)
            pick(map!.spots.count-1)
        } else if showLines,let i=world.spots.indices.first(where:{badge($0).0.contains(first)}) {
            pick(i)
        } else {
            let p=local(first)
            if showLines {
                for i in world.spots.indices {
                    let shape=world.spots[i].shape(size:world.size)
                    let nearest=shape.closest(p).point
                    if shape.area ? shape.path.contains(p) : nearest.distance(p)*s<15 {
                        pick(i)
                        overridePoint=shape.area ? p : nearest
                        window?.invalidateCursorRects(for:self)
                        return
                    }
                }
            }
            onMessage?(L("Нажмите «Точка / путь» и нарисуйте маршрут или выберите «Зона» и обведите область."))
        }
    }
    override func draw(_ dirtyRect:NSRect){
        NSColor(white:0.10,alpha:1).setFill()
        bounds.fill()
        let r=drawingRect
        (showDepth ? heat ?? photo : photo)?.draw(in:r,from:.zero,operation:.copy,fraction:1,respectFlipped:true,hints:nil)
        guard let world=map else{return}
        let s=r.width/world.width
        func point(_ x:CGFloat,_ y:CGFloat)->NSPoint {NSPoint(x:r.minX+x*s,y:r.minY+y*s)}
        NSGraphicsContext.saveGraphicsState()
        NSBezierPath(rect:r).addClip()
        if showMasks || world.objects.contains(where:{$0.source=="manual"}) {
            for (i,item) in world.objects.enumerated(){
                if !showMasks && item.source != "manual" {continue}
                for path in item.paths where path.count>2 {
                    let shape=NSBezierPath()
                    shape.move(to:point(path[0][0],path[0][1]))
                    for p in path.dropFirst(){shape.line(to:point(p[0],p[1]))}
                    shape.close()
                    tint(i).withAlphaComponent(current?.index==i ? 0.26 : 0.16).setFill()
                    shape.fill()
                    tint(i).setStroke();shape.lineWidth=1.6;shape.stroke()
                }
            }
        }
        if showLines && !manual,let spot=current {
            let shape=spot.shape(size:world.size)
            let curve=WalkShape(points:shape.points.map{point($0.x,$0.y)},area:shape.area).path
            if shape.area {mint.withAlphaComponent(0.22).setFill();curve.fill()}
            else {curve.setLineDash([4,5],count:2,phase:0)}
            curve.lineWidth=3;curve.lineJoinStyle = .round;curve.lineCapStyle = .round
            mint.setStroke();curve.stroke()
        }
        if showCat && !manual,let spot=current,let url=PetStyle.image(preview+"000"),
           let cat=NSImage(contentsOf:url) {
            let base=overridePoint ?? spot.anchor
            let anchor=point(base.x,base.y)
            let d=world.size*s*world.scale(at:base)
            let frame=CGRect(x:anchor.x-0.42*d,y:anchor.y-(preview=="Sit" ? 0.89 : 0.92)*d,width:d,height:d)
            cat.draw(in:frame,from:.zero,operation:.sourceOver,fraction:1,respectFlipped:true,hints:nil)
        }
        if showLines && !manual {
            for (i,spot) in world.spots.enumerated(){
                let active=i==selected
                let base=active ? overridePoint ?? spot.anchor : spot.anchor
                let pos=point(base.x,base.y)
                let dot=NSBezierPath(ovalIn:CGRect(x:pos.x-5,y:pos.y-5,width:10,height:10))
                (active ? mint : NSColor.white).setFill();dot.fill()
                NSColor.black.withAlphaComponent(0.7).setStroke();dot.lineWidth=1.5;dot.stroke()
                let (rect,text)=badge(i)
                let box=NSBezierPath(roundedRect:rect,xRadius:12,yRadius:12)
                (active ? mint : NSColor(white:0.09,alpha:0.9)).setFill(); box.fill()
                text.draw(at:NSPoint(x:rect.minX+11,y:rect.midY-text.size().height/2))
            }
        }
        if stroke.count>1 {
            let closed=closes(stroke)
            let curve=WalkShape(points:stroke,area:closed).path
            if closed {mint.withAlphaComponent(0.26).setFill();curve.fill()}
            curve.lineWidth=3;curve.lineJoinStyle = .round
            mint.setStroke();curve.stroke()
        }
        NSGraphicsContext.restoreGraphicsState()
    }
}

final class LabPanel:NSWindow {
    override var canBecomeKey:Bool {true}
    override func keyDown(with event:NSEvent){
        if event.modifierFlags.contains(.command), event.charactersIgnoringModifiers=="w" {close();return}
        super.keyDown(with:event)
    }
}
final class TopDown:NSView {override var isFlipped:Bool {true}}
final class VisionLab:NSObject {
    let window=LabPanel(contentRect:NSRect(x:0,y:0,width:1080,height:686),
                        styleMask:[.titled,.closable,.miniaturizable],backing:.buffered,defer:false)
    let canvas=MapView(frame:NSRect(x:18,y:68,width:770,height:534))
    let base=TopDown()
    let summary=NSTextField(labelWithString:"")
    let stats=NSTextField(labelWithString:"")
    let hint=NSTextField(labelWithString:"")
    let title=NSTextField(labelWithString:"")
    let action=NSButton()
    let pose=NSButton()
    let manualButton=NSButton()
    let areaButton=NSButton()
    let whereTo=NSPopUpButton()
    let details=NSScrollView()
    let progress=NSProgressIndicator()
    var desktop:NSScreen?
    var input:URL?
    var generation=0
    var onVisit:((NSScreen,World,Int)->Bool)?
    var onDesktop:((NSScreen,World)->Void)?
    var onPlace:((NSScreen,World,Perch,CGPoint,Bool)->Void)?
    var catSize:CGFloat=220
    var monitor:NSScreen?
    var result: VisionResult?
    // Store only the applied route and landing next to the cached analysis.
    var routeFile:URL? {
        guard desktop != nil,let key=result?.cacheKey else{return nil}
        return Analyzer.cache.appendingPathComponent(key).appendingPathComponent("walk.json")
    }
    func saveChoice(_ spot:Perch,at anchor:CGPoint){
        guard let file=routeFile else{return}
        guard spot.index == -1 else {try? FileManager.default.removeItem(at:file);return}
        let value=Perch(index:-1,left:spot.left,right:spot.right,y:anchor.y,landing:anchor.x,route:spot.route)
        try? JSONEncoder().encode(value).write(to:file,options:.atomic)
    }
    var loading=false
    let queue=DispatchQueue(label:"local.cat.pepepet.analysis",qos:.userInitiated)

    override init(){
        super.init()
        window.title="Pepepet  ·  "+L("Карта обоев")
        window.isReleasedWhenClosed=false
        window.level = .floating
        window.contentView=base
        window.center()
        base.wantsLayer=true
        base.layer?.backgroundColor=NSColor.windowBackgroundColor.cgColor
        func add(_ v:NSView,_ x:CGFloat,_ y:CGFloat,_ w:CGFloat,_ h:CGFloat){
            v.frame=NSRect(x:x,y:y,width:w,height:h)
            base.addSubview(v)
        }
        func text(_ label:NSTextField,_ str:String,_ x:CGFloat,_ y:CGFloat,_ w:CGFloat,_ size:CGFloat,_ weight:NSFont.Weight){
            if label !== title && label !== summary {relabel.append{label.stringValue=L(str)}}
            label.stringValue=L(str);label.font = .systemFont(ofSize:size,weight:weight)
            label.lineBreakMode = .byTruncatingTail
            add(label,x,y,w,size+9)
        }
        func button(_ name:String,_ x:CGFloat,_ tag:Int,_ width:CGFloat){
            let b=NSButton(title:L(name),target:self,action:#selector(command(_:)))
            b.tag=tag
            relabel.append{b.title=L(name)}
            add(b,x,16,width,34)
        }
        text(title,L("Карта обоев"),21,18,390,21,.bold)
        button("Пример",414,1,98)
        button("Мои обои",515,2,123)
        button("Открыть…",642,3,144)
        progress.style = .spinning;progress.controlSize = .small;progress.isDisplayedWhenStopped=false
        add(progress,389,25,16,16)
        base.addSubview(canvas)
        canvas.onTags={[weak self] in self?.saveTags()}
        canvas.onMessage={[weak self] str in self?.hint.stringValue=str}
        manualButton.bezelStyle = .rounded
        manualButton.target=self;manualButton.action=#selector(toggleManual)
        add(manualButton,804,495,144,34)
        areaButton.bezelStyle = .rounded
        areaButton.target=self;areaButton.action=#selector(toggleArea)
        add(areaButton,948,495,116,34)
        canvas.wantsLayer=true
        canvas.layer?.cornerRadius=12
        canvas.layer?.masksToBounds=true
        for (i,name) in ["Маски","Места","Глубина","Кот"].enumerated(){
            let box=NSButton(checkboxWithTitle:L(name),target:self,action:#selector(toggle(_:)))
            relabel.append{box.title=L(name)}
            if i==0 {canvas.onMasks={[weak box] in box?.state = .on}}
            if i==1 {canvas.onReveal={[weak box] in box?.state = .on}}
            box.tag=i;box.state=i==2 || i==0 ? .off : .on
            add(box,21+CGFloat(i)*107,615,102,22)
        }
        add(stats,424,616,360,22)
        stats.font = .monospacedDigitSystemFont(ofSize:12,weight:.regular)
        stats.alignment = .right;stats.textColor = .secondaryLabelColor
        add(hint,21,646,767,28)
        hint.textColor = .secondaryLabelColor;hint.font = .systemFont(ofSize:12)
        text(NSTextField(labelWithString:""),"ОКРУЖЕНИЕ",810,23,242,11,.semibold)
        text(summary,"—",810,47,249,22,.bold)
        text(NSTextField(labelWithString:""),"ПРЕДМЕТЫ",810,119,249,11,.semibold)
        details.hasVerticalScroller=true;details.drawsBackground=false
        add(details,808,144,252,267)
        text(NSTextField(labelWithString:""),"МЕСТО ДЛЯ КОТА",810,435,246,11,.semibold)
        add(whereTo,804,459,260,34)
        whereTo.target=self;whereTo.action=#selector(changeSpot)
        for (i,b) in [pose,action].enumerated(){
            b.bezelStyle = .rounded;b.tag=i+4;b.target=self;b.action=#selector(command(_:))
            add(b,804,533+CGFloat(i)*41,260,36)
        }
        action.title=L("Посадить на рабочий стол")
        action.bezelColor = .controlAccentColor
        let retry=NSButton(title:L("Анализировать заново"),target:self,action:#selector(command(_:)))
        relabel.append{retry.title=L("Анализировать заново")}
        retry.tag=6;retry.bezelStyle = .rounded
        add(retry,804,625,260,34)
        add(raw,810,80,244,24);raw.textColor = .secondaryLabelColor;raw.font = .systemFont(ofSize:12)
        canvas.onSelect={[weak self] in self?.updateSelection()}
        updateSelection()
    }
    let raw=NSTextField(labelWithString:"")
    func open(on screen:NSScreen?,size:CGFloat,wallpaper:Bool){
        monitor=screen;catSize=size
        window.makeKeyAndOrderFront(nil)
        NSApp.activate(ignoringOtherApps:true)
        if wallpaper {loadDesktop()}
        else if input==nil || desktop != nil {loadExample()}
    }
    func loadExample(){load(Analyzer.resources.appendingPathComponent("sample.jpg"),screen:nil)}
    func loadDesktop(){
        guard let m=monitor ?? NSScreen.main, let url=NSWorkspace.shared.desktopImageURL(for:m) else {
            hint.stringValue=L("Система не вернула файл обоев. Откройте статичное изображение вручную.")
            return
        }
        load(url,screen:m)
    }
    @objc func command(_ b:NSButton){
        switch b.tag {
        case 1:loadExample()
        case 2:loadDesktop()
        case 3:
            let panel=NSOpenPanel()
            panel.allowedContentTypes=[.image];panel.allowsMultipleSelection=false
            panel.beginSheetModal(for:window){[weak self] status in
                if status == .OK,let url=panel.url{self?.load(url,screen:nil)}
            }
        case 4:
            canvas.preview=canvas.preview=="Sit" ? "Sleep":"Sit"
            canvas.needsDisplay=true;updateSelection()
        case 5:
            if let screen=desktop,let map=canvas.map,let p=canvas.current {
                guard NSWorkspace.shared.desktopImageURL(for:screen)==input else {loadDesktop();return}
                saveChoice(p,at:canvas.overridePoint ?? p.anchor)
                onPlace?(screen,map,p,canvas.overridePoint ?? p.anchor,canvas.preview=="Sleep")
                window.orderOut(nil)
            }
        default: if let url=input {load(url,screen:desktop,refresh:true)}
        }
    }
    @objc func toggle(_ sender:NSButton){
        let flag=sender.state == .on
        switch sender.tag{
        case 0:canvas.showMasks=flag
        case 1:canvas.showLines=flag;updateSelection()
        case 2:canvas.showDepth=flag
        default:canvas.showCat=flag
        }
        canvas.needsDisplay=true
    }
    @objc func toggleManual(){
        canvas.manual = !canvas.manual || canvas.drawArea
        canvas.drawArea=false
        updateSelection()
    }
    @objc func toggleArea(){
        canvas.drawArea.toggle()
        canvas.manual=canvas.drawArea
        updateSelection()
    }
    @objc func changeSpot(){canvas.pick(whereTo.indexOfSelectedItem)}
    func updateSelection(){
        whereTo.removeAllItems()
        if let world=canvas.map {
            for (i,spot) in world.spots.enumerated(){
                let name=spot.name(in:world)
                whereTo.addItem(withTitle:"\(i+1).  \(name)")
            }
        }
        let valid=canvas.current != nil
        if valid {whereTo.selectItem(at:canvas.selected)}
        else {whereTo.addItem(withTitle:loading ? L("Анализ…") : L("Укажите место на фото"))}
        whereTo.isEnabled=valid
        canvas.window?.invalidateCursorRects(for:canvas)
        manualButton.isEnabled=canvas.map != nil
        areaButton.isEnabled=canvas.map != nil
        manualButton.title=canvas.manual && !canvas.drawArea ? L("Отмена") : L("Точка / путь")
        areaButton.title=canvas.drawArea ? L("Отмена") : L("Зона")
        if canvas.map != nil {
            if canvas.drawArea {
                hint.stringValue=L("Обведите свободную область мышью. Кот будет выбирать места внутри неё.")
            } else if !valid || canvas.manual {
                hint.stringValue=L("Щёлкните для посадки или зажмите кнопку и нарисуйте любой путь. Замкнутый контур создаёт зону.")
            } else if !canvas.showLines {
                hint.stringValue=L("Включите «Места», чтобы видеть границы прогулки.")
            } else if canvas.current?.index == -2 {
                hint.stringValue=L("Свободной мебели не видно. Выбран край экрана. Нарисуйте свой путь или обведите зону.")
            } else if canvas.current?.route?.area == true {
                hint.stringValue=L("Кот гуляет внутри выделенной зоны. Щёлкните внутри, чтобы изменить точку посадки.")
            } else {
                hint.stringValue=L("Точка — положение лап. Нарисуйте путь или замкните контур, чтобы кот гулял внутри зоны.")
            }
        }
        pose.isEnabled=valid && !canvas.manual
        pose.title=canvas.preview=="Sit" ? L("Уложить спать") : L("Посадить")
        action.isEnabled=valid && desktop != nil && !canvas.manual
        action.toolTip=L("Доступно для статического фона, открытого через «Мои обои»")
        action.title=canvas.preview=="Sit" ? L("Посадить на рабочий стол"):L("Уложить на рабочем столе")
    }
    func load(_ url:URL,screen:NSScreen?,refresh:Bool=false){
        generation+=1
        let token=generation
        input=url;desktop=screen
        title.stringValue=screen != nil ? L("Мои обои") : url==Analyzer.resources.appendingPathComponent("sample.jpg") ? L("Гостиная · пример") : url.lastPathComponent
        let size=catSize
        loading=true
        result=nil;canvas.map=nil;canvas.heat=nil;canvas.photo=nil
        canvas.manual=false;canvas.drawArea=false;canvas.stroke=[];canvas.down=nil;canvas.selected=0;canvas.overridePoint=nil;canvas.preview="Sit"
        canvas.needsDisplay=true
        details.documentView=nil
        progress.startAnimation(nil)
        summary.stringValue=L("Анализ…");stats.stringValue="";raw.stringValue=""
        hint.stringValue=L("Обработка на этом Mac. Изображение остаётся на компьютере.")
        updateSelection()
        do {
            let rep=try Analyzer.read(url,screen:screen)
            guard let png=rep.representation(using:.png,properties:[:]) else {throw VisionFailure(L("Ошибка чтения файла"))}
            let scale=screen.map{CGFloat(rep.pixelsWide)/$0.frame.width} ?? CGFloat(min(rep.pixelsWide,rep.pixelsHigh))*0.22/size
            let px=max(24,Int(size*scale))
            canvas.photo=NSImage(cgImage:rep.cgImage!,size:rep.size)
            queue.async{
                let result=Result{try Analyzer.analyze(png,size:px,refresh:refresh)}
                DispatchQueue.main.async{
                    guard self.generation==token else{return}
                    switch result{
                    case .success(let value):self.show(value)
                    case .failure(let error):self.fail(error)
                    }
                }
            }
        } catch {fail(error)}
    }
    func fail(_ error:Error){
        loading=false
        progress.stopAnimation(nil);summary.stringValue=L("Нет данных")
        hint.stringValue=error.localizedDescription
        updateSelection()
    }
    func show(_ result:VisionResult){
        self.result=result;loading=false
        var map=result.map.annotated(result.cacheKey)
        map.addScreenEdge(desktop)
        if let file=routeFile,let data=try? Data(contentsOf:file),
           let saved=try? JSONDecoder().decode(Perch.self,from:data),saved.index == -1,
           saved.route?.points.isEmpty != true {
            map.spots.append(saved)
            canvas.selected=map.spots.count-1
        }
        if let screen=desktop {onDesktop?(screen,map)}
        canvas.map=map;canvas.heat=NSImage(data:result.heat);canvas.needsDisplay=true
        progress.stopAnimation(nil)
        describe(result,map)
        objectList(map)
        updateSelection()
        hint.stringValue=L("Нажмите на название предмета для реакции. Правый клик по картинке — добавить свою отметку.")
    }
    func describe(_ result:VisionResult,_ map:World) {
        summary.stringValue=L(map.scene)
        raw.stringValue="TinyCLIP · \(L(map.rawScene)) · \(Int((map.share*100).rounded()))%"
        raw.toolTip=L("Относительная оценка среди 17 сцен. Итог учитывает также распознанные предметы.")
        let ms=L("мс"),mib=L("МиБ")
        stats.stringValue=result.cached ? L("Из кеша")+" · \(result.elapsed < 1 ? "<1" : String(result.elapsed)) "+ms :
            "\(result.elapsed) "+ms+"  ·  "+L("пик")+" \(map.peak) "+mib
        stats.toolTip=L("Анализатор при первом запуске")+" · \(map.ms) "+ms+", \(map.peak) "+mib+". "+L("Без декодирования фото в окне.")
    }
    private var relabel=[()->Void]()
    func refreshLanguage() {
        window.title="Pepepet  ·  "+L("Карта обоев")
        relabel.forEach{$0()}
        if let url=input {
            title.stringValue=desktop != nil ? L("Мои обои") : url==Analyzer.resources.appendingPathComponent("sample.jpg") ? L("Гостиная · пример") : url.lastPathComponent
        } else {title.stringValue=L("Карта обоев")}
        if let result=result,let map=canvas.map {
            describe(result,map)
            objectList(map)
        } else if loading {
            summary.stringValue=L("Анализ…")
            hint.stringValue=L("Обработка на этом Mac. Изображение остаётся на компьютере.")
        } else if input != nil {summary.stringValue=L("Нет данных")}
        updateSelection()
        canvas.needsDisplay=true
    }
    func objectList(_ map:World){
        let height=map.objects.reduce(CGFloat(0)){sum,item in sum+(item.reason==nil ? 35:51)}
        let list=TopDown(frame:NSRect(x:0,y:0,width:233,height:max(40,height)))
        var y:CGFloat=0
        for (i,item) in map.objects.enumerated(){
            if let reason=item.reason {
                let sub=NSTextField(labelWithString:L(reason))
                sub.font = .systemFont(ofSize:11)
                sub.textColor = .systemOrange
                sub.frame=NSRect(x:21,y:y+26,width:210,height:19)
                list.addSubview(sub)
            }
            let dot=NSTextField(labelWithString:"●")
            dot.textColor=tint(i);dot.frame=NSRect(x:0,y:y+6,width:20,height:21)
            let label=NSButton(title:L(item.label),target:self,action:#selector(inspectObject(_:)))
            label.isBordered=false;label.alignment = .left;label.tag=i
            label.isEnabled=item.move != nil
            label.toolTip=item.move.map{L("Реакция")+" · "+$0.title} ?? item.reason.map(L)
            label.frame=NSRect(x:21,y:y+6,width:151,height:22)
            let conf=NSTextField(labelWithString:"\(Int((item.confidence*100).rounded()))%")
            if item.source=="manual"{conf.stringValue=L("вручную")}
            else if item.source=="crop" || item.source=="region" {conf.stringValue="≈"+conf.stringValue;conf.toolTip=L("Приблизительная оценка TinyCLIP")}
            conf.font = .systemFont(ofSize:11)
            conf.frame=NSRect(x:175,y:y+6,width:56,height:22)
            conf.alignment = .right;conf.textColor = .secondaryLabelColor
            [dot,label,conf].forEach{list.addSubview($0)}
            y+=item.reason==nil ? 35 : 51
        }
        if map.objects.isEmpty {list.addSubview(NSTextField(labelWithString:L("Предметы не найдены")))}
        details.documentView=list
    }
}
