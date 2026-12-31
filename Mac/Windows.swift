import Cocoa

// WindowServer reports a top-left origin on the primary display. AppKit uses bottom-left.
struct WindowBox {
    let id:CGWindowID
    let pid:pid_t
    let rect:CGRect
    static func read(including testIDs:Set<CGWindowID>?=nil)->[Self] {
        let options:CGWindowListOption=[.optionOnScreenOnly,.excludeDesktopElements]
        guard let list=CGWindowListCopyWindowInfo(options,kCGNullWindowID) as? [[String:Any]],
              let top=NSScreen.screens.first?.frame.maxY else{return []}
        return list.compactMap { info in
            guard let id=info[kCGWindowNumber as String] as? CGWindowID,
                  let pid=info[kCGWindowOwnerPID as String] as? pid_t,
                  testIDs?.contains(id) ?? (pid != getpid()),
                  (info[kCGWindowLayer as String] as? Int)==0,
                  (info[kCGWindowAlpha as String] as? Double ?? 1)>0.05,
                  let b=info[kCGWindowBounds as String] as? [String:CGFloat],
                  let x=b["X"],let y=b["Y"],let w=b["Width"],let h=b["Height"],
                  w>24,h>28 else{return nil}
            return Self(id:id,pid:pid,rect:CGRect(x:x,y:top-y-h,width:w,height:h))
        }
    }
}
struct Ledge {
    static let inset:CGFloat=4
    let box:WindowBox
    let left,right,y:CGFloat
    var path:WalkShape {
        WalkShape(points:[CGPoint(x:left,y:y),CGPoint(x:right,y:y)],area:false)
    }
    func same(_ b:Self)->Bool {box.id==b.box.id && box.pid==b.box.pid}
    func clamp(_ x:CGFloat)->CGFloat {min(right,max(left,x))}
    static func edges(_ boxes:[WindowBox],area:CGRect,size d:CGFloat)->[Self] {
        var result=[Self]()
        // Starting at the front, remove intervals hidden behind any nearer window.
        for (i,box) in boxes.enumerated(){
            let r=box.rect, y=r.maxY
            guard r.width>=max(146,d*0.78), r.height>=85,
                  y>area.minY+12,y+0.62*d<=area.maxY else{continue}
            let lo=max(area.minX+d*0.43,r.minX+d*0.25)
            let hi=min(area.maxX-d*0.43,r.maxX-d*0.25)
            guard hi>lo else{continue}
            var spans=[lo...hi]
            for above in boxes.prefix(i) where above.rect.minY<y+0.58*d && above.rect.maxY>y-4 {
                let a=above.rect.minX-d*0.33,b=above.rect.maxX+d*0.33
                var next=[ClosedRange<CGFloat>]()
                for span in spans {
                    if a>span.lowerBound {next.append(span.lowerBound...min(a,span.upperBound))}
                    if b<span.upperBound {next.append(max(b,span.lowerBound)...span.upperBound)}
                }
                spans=next
            }
            for span in spans where span.upperBound-span.lowerBound>=max(22,d*0.13) {
                result.append(Self(box:box,left:span.lowerBound,right:span.upperBound,y:y-inset))
            }
        }
        return result
    }
}

final class WindowMap {
    var attached:Ledge?
    var landing:Ledge?
    var previous:TimeInterval = -10
    var cache=[WindowBox]()
    var testIDs:Set<CGWindowID>?
    var disabled=false
    func refresh(force:Bool=false){
        let now=ProcessInfo.processInfo.systemUptime
        guard force || now-previous>0.075 else{return}
        cache=WindowBox.read(including:testIDs)
        previous=now
    }
    func edges(_ screen:NSScreen,_ size:CGFloat,force:Bool=false)->[Ledge]{
        refresh(force:force)
        return Ledge.edges(cache,area:screen.visibleFrame,size:size)
    }
}

extension KittenView {
    var windowsEnabled:Bool {
        !ledges.disabled && PetLayer.read(layerDefaults) == .front && !layerDefaults.bool(forKey:"ignoreWindowEdges")
    }
    func availableEdges(refresh:Bool=false)->[Ledge]{
        guard windowsEnabled,let screen=window?.screen ?? NSScreen.main else{return []}
        return ledges.edges(screen,bounds.width,force:refresh)
    }

    @discardableResult func jumpToWindow(_ chosen:Ledge?=nil)->Bool {
        guard let win=window,!airborne else{return false}
        let x=win.frame.minX+pawX, y=win.frame.minY+contactRatio*bounds.width
        let edges=availableEdges(refresh:true).filter{edge in
            if let source=chosen {return edge.same(source)}
            return ledges.attached?.same(edge) != true
        }
        func distance(_ e:Ledge)->CGFloat {hypot(e.clamp(x)-x,e.y-y)}
        guard let edge=edges.min(by:{distance($0)<distance($1)}) else{return false}
        let margin=min(bounds.width*0.10,(edge.right-edge.left)*0.16)
        let leftSide=x<(edge.left+edge.right)/2
        let point=CGPoint(x:leftSide ? edge.left+margin : edge.right-margin,y:edge.y)
        travel(to:point,along:edge.path,edge:edge,pose:.sit,faceRight:leftSide)
        return true
    }

    func leaveWindow(){
        if let target=journey?.edge {
            releasePerch()
            beginFall(excluding:target.box.id)
            return
        }
        guard let source=ledges.attached else{return}
        releasePerch()
        beginFall(excluding:source.box.id)
    }

    // An already occupied edge may be narrower after a size change. Keep the
    // contact if the window still exists and use the largest scale that fits.
    func fittedWidth(for edge:Ledge,on screen:NSScreen)->CGFloat {
        let headroom=max(0,screen.visibleFrame.maxY-edge.box.rect.maxY)
        return max(70,min(bounds.width,headroom/0.62,edge.box.rect.width/0.78))
    }

    func followWindow(){
        guard let old=ledges.attached, let win=window,var w=perch else{return}
        let x=w.point.x
        guard windowsEnabled,let display=win.screen else{leaveWindow();return}
        ledges.refresh()
        let box=ledges.cache.first{$0.id==old.box.id && $0.pid==old.box.pid}
        let live=Ledge(box:box ?? old.box,left:old.left,right:old.right,y:old.y)
        let edges=ledges.edges(display,fittedWidth(for:live,on:display)).filter{old.same($0)}
        guard let edge=edges.min(by:{abs($0.clamp(x)-x)<abs($1.clamp(x)-x)}) else{
            leaveWindow();return
        }
        if old.left==edge.left && old.right==edge.right && old.y==edge.y && old.box.rect==edge.box.rect {return}
        let point=CGPoint(x:edge.clamp(x+edge.box.rect.minX-old.box.rect.minX),y:edge.y)
        let direction=w.direction
        w=Walker(shape:edge.path,at:point)
        w.direction=direction
        perch=w;ledges.attached=edge;baseline=edge.y
        win.setFrameOrigin(CGPoint(x:point.x-pawX,y:point.y-contactRatio*bounds.height))
    }
    func windowBelow(_ p:CGPoint,screen:NSScreen,excluding id:CGWindowID?=nil)->Ledge? {
        guard windowsEnabled else{return nil}
        return ledges.edges(screen,bounds.width).filter{e in
            e.box.id != id && e.y<p.y-3 && e.left<=p.x && e.right>=p.x
        }.max{$0.y<$1.y}
    }
    func windowCommands(_ menu:NSMenu){
        let top=PetLayer.read(layerDefaults) == .front
        let allow=menu.addItem(withTitle:L("Ходить по окнам"),action:#selector(windowCommand(_:)),keyEquivalent:"")
        allow.target=self;allow.tag=0
        allow.state=windowsEnabled ? .on : .off
        if !top {allow.action=nil;allow.toolTip=L("Доступно в режиме «Поверх окон»")}
        guard windowsEnabled else{return}
        let edges=availableEdges(refresh:true)
        if ledges.attached != nil {
            let down=menu.addItem(withTitle:L("Спрыгнуть с окна"),action:#selector(windowCommand(_:)),keyEquivalent:"")
            down.target=self;down.tag=2
        }
        let possible=edges.contains{ledges.attached?.same($0) != true}
        let jump=menu.addItem(withTitle:possible ? L("Забраться на окно") : L("Нет места над окном"),action:possible ? #selector(windowCommand(_:)) : nil,keyEquivalent:"")
        jump.target=self;jump.tag=1
        jump.toolTip=L("Оставьте над окном свободное место по высоте кота.")
    }
    @objc func windowCommand(_ b:NSMenuItem){
        switch b.tag {
        case 0:
            layerDefaults.set(windowsEnabled,forKey:"ignoreWindowEdges")
            if !windowsEnabled {leaveWindow()}
        case 1:jumpToWindow()
        default:leaveWindow()
        }
    }
}
