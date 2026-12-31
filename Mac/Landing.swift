import Cocoa

enum PetStyle {
    static var mint=UserDefaults.standard.bool(forKey:"mintCat")
    static var perspective = !UserDefaults.standard.bool(forKey:"flatScale")
    static func image(_ frame:String)->URL? {
        Bundle.main.url(forResource:frame,withExtension:"png",subdirectory:mint ? "Mint" : nil)
    }
}

extension World {
    // Relative inverse depth is not a metric distance. Blend it with perspective
    // from screen height and cap the range so the pet stays easy to grab.
    func scale(at p:CGPoint)->CGFloat {
        guard PetStyle.perspective, proximity.count==40 else{return 1}
        let x=min(62.999,max(0,p.x/width*64-0.5))
        let y=min(38.999,max(0,p.y/height*40-0.5))
        let col=Int(x),row=Int(y)
        func sample(_ r:Int)->CGFloat {
            let line=proximity[r]
            guard line.count==64 else{return 0.5}
            let a=CGFloat(line[col]),b=CGFloat(line[col+1])
            return (a+(b-a)*(x-CGFloat(col)))/255
        }
        let a=sample(row),b=sample(row+1)
        let depth=a+(b-a)*(y-CGFloat(row))
        return min(1,max(0.48,0.46+0.34*depth+0.24*p.y/height))
    }
    func withManual(_ key:String)->World {
        var map=self
        let file=Analyzer.cache.appendingPathComponent(key).appendingPathComponent("walk.json")
        if let data=try? Data(contentsOf:file),
           let saved=try? JSONDecoder().decode(Perch.self,from:data),saved.index == -1,
           saved.route?.points.isEmpty != true {map.spots.append(saved)}
        return map
    }
}

struct CatchPoint {
    let point:CGPoint
    let shape:WalkShape?
    let scale:CGFloat
}

struct Desk {
    let map:World
    let frame:CGRect
    func project(_ p:CGPoint)->CGPoint {
        CGPoint(x:frame.minX+p.x*frame.width/map.width,y:frame.maxY-p.y*frame.height/map.height)
    }
    func pixel(_ p:CGPoint)->CGPoint {
        CGPoint(x:(p.x-frame.minX)*map.width/frame.width,y:(frame.maxY-p.y)*map.height/frame.height)
    }
    func scale(at p:CGPoint)->CGFloat {map.scale(at:pixel(p))}
    func route(_ spot:Perch)->WalkShape {
        let local=spot.shape(size:map.size)
        return WalkShape(points:local.points.map(project),area:local.area)
    }

    // Vertical ray versus the center lines of all walkable spans and manually
    // drawn regions. AppKit Y points up, so the nearest hit has the highest Y.
    func catchBelow(_ feet:CGPoint, floor:CGFloat)->CatchPoint? {
        var best:CatchPoint?
        for spot in map.spots+map.bands where spot.index != -2 {
            let shape=route(spot)
            let points=shape.points
            func offer(_ p:CGPoint){
                guard p.y<=feet.y+1, p.y>=floor, p.y>(best?.point.y ?? -.infinity) else{return}
                best=CatchPoint(point:p,shape:shape,scale:scale(at:p))
            }
            if points.count==1 {
                if abs(points[0].x-feet.x)<map.size*frame.width/map.width*0.18 {offer(points[0])}
                continue
            }
            if shape.area && shape.path.contains(feet){offer(feet)}
            for i in 0..<(shape.area ? points.count : points.count-1) {
                let a=points[i],b=points[(i+1)%points.count]
                let dx=b.x-a.x
                if abs(dx)<0.01 {
                    if !shape.area && abs(feet.x-a.x)<2 && feet.y>=min(a.y,b.y) {
                        offer(CGPoint(x:a.x,y:min(feet.y,max(a.y,b.y))))
                    }
                    continue
                }
                let t=(feet.x-a.x)/dx
                guard t>=0 && t<=1 else{continue}
                var p=a.toward(b,t)
                if shape.area {
                    p.y-=1
                    if !shape.path.contains(p) {continue}
                }
                offer(p)
            }
        }
        return best
    }
}

struct Fall {
    let start:CGPoint
    let fromScale:CGFloat
    let hit:CatchPoint
    let duration:CGFloat
    var elapsed:CGFloat=0
    init(start:CGPoint,scale:CGFloat,hit:CatchPoint){
        self.start=start;self.hit=hit;self.fromScale=scale
        duration=max(0.10,sqrt(max(0,start.y-hit.point.y)*2/3200))
    }
    mutating func advance(_ seconds:CGFloat)->(CGPoint,CGFloat,Bool){
        elapsed+=seconds
        let t=min(1,elapsed/duration)
        return (start.toward(hit.point,t*t),fromScale+(hit.scale-fromScale)*t*t,t>=1)
    }
}

extension KittenView {
    var pawX:CGFloat {bounds.width*(mirror ? 0.58 : 0.42)}
    func attach(_ world:World,screen:NSScreen){
        desk=Desk(map:world,frame:screen.frame)
        deskURL=NSWorkspace.shared.desktopImageURL(for:screen)
        surroundings=world.scene
    }

    func prepare(_ screen:NSScreen){
        guard let url=NSWorkspace.shared.desktopImageURL(for:screen) else {desk=nil;return}
        if desk?.frame==screen.frame && deskURL==url {return}
        if loadingFrame==screen.frame && deskURL==url {return}
        desk=nil
        loadingFrame=screen.frame
        deskURL=url
        let key=UUID()
        analysisID=key
        let size=bounds.width
        // Let the pet keep animating while the separate process is running.
        DispatchQueue.main.async{[weak self] in
            guard let self=self,self.analysisID==key else{return}
            guard let rep=try? Analyzer.read(url,screen:screen),
                  let input=rep.representation(using:.png,properties:[:]) else{
                self.loadingFrame=nil;return
            }
            let px=max(24,Int(size*CGFloat(rep.pixelsWide)/screen.frame.width))
            lab.queue.async{
                let value=try? Analyzer.analyze(input,size:px)
                DispatchQueue.main.async {
                    guard self.analysisID==key else{return}
                    self.loadingFrame=nil
                    if let result=value {self.attach(result.map.withManual(result.cacheKey).annotated(result.cacheKey),screen:screen)}
                }
            }
        }
    }

    func beginFall(excluding id:CGWindowID?=nil){
        guard let win=window,let screen=win.screen ?? NSScreen.main else{return}
        indicator.orderOut(nil)
        if windowsEnabled {ledges.refresh(force:true)}
        let (feet,hit)=destination(win,screen,excluding:id)
        ledges.landing=windowBelow(feet,screen:screen,excluding:id)
        falling=Fall(start:feet,scale:visualScale,hit:hit)
        releaseTime=nil
        lastStep=ProcessInfo.processInfo.systemUptime
    }

    func airborneTick()->Bool {
        if releaseTime != nil && (loadingFrame==nil || ProcessInfo.processInfo.systemUptime-releaseTime!>4){
            beginFall()
        }
        if dragged || releaseTime != nil {
            if dragged {followMouse()}
            updateMarker()
            swingSpeed=(swingSpeed-swing*0.15)*0.8
            swing=max(-0.25,min(0.25,swing+swingSpeed))
            heldFrame+=1
            if !PetStyle.mint {heldFrame%=40}
            else if heldFrame>=carryMove.length {
                heldFrame=0
                if carryMove == .held {heldCycles+=1}
                carryMove=carryMove == .held && heldCycles%2==0 ? .squirm : .held
            }
            visualScale+=(1-visualScale)*0.18
            renderFrame()
            return true
        }
        guard var motion=falling,let win=window else{return false}
        if let target=ledges.landing {
            let stillHere=availableEdges().contains{$0.same(target) && $0.y==target.y && $0.left==target.left && $0.right==target.right}
            if !stillHere {beginFall();return true}
        }
        let now=ProcessInfo.processInfo.systemUptime
        let (feet,scale,done)=motion.advance(min(0.1,now-lastStep))
        lastStep=now
        visualScale=scale
        win.setFrameOrigin(CGPoint(x:feet.x-pawX,y:feet.y-0.11*bounds.width))
        falling=motion
        if done {
            falling=nil
            ledges.attached=ledges.landing;ledges.landing=nil
            perch=motion.hit.shape.map{Walker(shape:$0,at:feet)}
            baseline=perch == nil ? nil : feet.y
            if PetStyle.mint {start(.land)}
            else {start(.jump);frameNumber=23}
        }
        renderFrame()
        return true
    }
}

// A small, click-through target is shown only while the user is carrying a pet.
final class DropMarker:NSView {
    var supported=false
    override func draw(_ rect:NSRect) {
        NSColor.clear.setFill();bounds.fill(using:.copy)
        let ring=NSBezierPath(ovalIn:bounds.insetBy(dx:3,dy:3))
        NSColor.black.withAlphaComponent(0.3).setFill();ring.fill()
        NSColor.black.withAlphaComponent(0.55).setStroke();ring.lineWidth=4;ring.stroke()
        (supported ? mint : NSColor.white).setStroke();ring.lineWidth=2;ring.stroke()
    }
    static func makeWindow()->NSPanel {
        let panel=NSPanel(contentRect:CGRect(x:0,y:0,width:80,height:19),
                          styleMask:[.borderless,.nonactivatingPanel],backing:.buffered,defer:false)
        panel.isOpaque=false;panel.backgroundColor = .clear;panel.hasShadow=false
        panel.hidesOnDeactivate=false;panel.ignoresMouseEvents=true
        panel.level = .floating
        panel.collectionBehavior=[.canJoinAllSpaces,.ignoresCycle]
        panel.contentView=DropMarker(frame:panel.contentView!.bounds)
        return panel
    }
}

extension KittenView {
    func destination(_ win:NSWindow,_ screen:NSScreen,excluding id:CGWindowID?=nil)->(CGPoint,CatchPoint){
        let feet=CGPoint(x:win.frame.minX+pawX,y:win.frame.minY+0.11*bounds.width)
        let ground=screen.visibleFrame.minY+0.04*bounds.width
        let edge=CatchPoint(point:CGPoint(x:feet.x,y:ground),shape:nil,scale:1)
        if let ledge=windowBelow(feet,screen:screen,excluding:id){
            return (feet,CatchPoint(point:CGPoint(x:feet.x,y:ledge.y),shape:ledge.path,scale:1))
        }
        let hit=desk?.frame==screen.frame ? desk?.catchBelow(feet,floor:ground) ?? edge : edge
        return (feet,hit)
    }
    func updateMarker(){
        guard let win=window,let screen=win.screen,loadingFrame==nil else {
            indicator.orderOut(nil);return
        }
        let (_,hit)=destination(win,screen)
        let width=max(28,bounds.width*0.38*hit.scale)
        indicator.setFrame(CGRect(x:hit.point.x-width/2,y:hit.point.y-9,width:width,height:18),display:false)
        let ring=indicator.contentView as! DropMarker
        ring.supported=hit.shape != nil
        ring.needsDisplay=true
        indicator.level=win.level
        indicator.order(.below,relativeTo:win.windowNumber)
    }
}
