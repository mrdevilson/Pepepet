import Cocoa

struct Motif:Decodable {
    let kind:Int
    let label,action,group:String
    static let all:[Motif] = {
        let file=Analyzer.resources.appendingPathComponent("objects.json")
        return (try? JSONDecoder().decode([Motif].self,from:Data(contentsOf:file))) ?? []
    }()
    static let byID=Dictionary(uniqueKeysWithValues:all.map{($0.kind,$0)})
    var move:Action {
        guard let result=Action(rawValue:action) else{return .sit}
        if PetStyle.mint || Action.orangeMoves.contains(result) {return result}
        switch result {
        case .knead,.wash:return .pet
        case .pounce,.startle,.roll,.ball,.butterfly:return .jump
        case .dance:return .wave
        default:return .sit
        }
    }
}

extension ObjectMask {
    var box:CGRect {
        var r=CGRect.null
        for path in paths {
            for p in path where p.count==2 {r=r.union(CGRect(x:p[0],y:p[1],width:1,height:1))}
        }
        return r
    }
    var move:Action? {
        guard reason==nil else{return nil}
        return Motif.byID[kind]?.move
    }
    func gap(from p:CGPoint)->CGFloat {
        let r=box
        return hypot(max(0,max(r.minX-p.x,p.x-r.maxX)),max(0,max(r.minY-p.y,p.y-r.maxY)))
    }
}

extension World {
    // Manual annotations are independent of the detection model and never create
    // automatic support geometry. Their indices follow all original detections.
    func annotated(_ key:String)->World {
        var value=self
        if let bytes=try? Data(contentsOf:Analyzer.cache.appendingPathComponent(key).appendingPathComponent("tags.json")),
           let marks=try? JSONDecoder().decode([ObjectMask].self,from:bytes) {
            value.objects += marks.filter{$0.source=="manual" && Motif.byID[$0.kind] != nil && !$0.box.isNull}
        }
        return value
    }

    func visit(_ item:Int, from p:CGPoint)->(Perch,CGPoint)? {
        guard objects.indices.contains(item),objects[item].move != nil else{return nil}
        let obj=objects[item],r=obj.box
        guard !r.isNull else{return nil}
        let own=spots.first{$0.index==item}
        if let place=own{return (place,place.anchor)}
        var best:(CGFloat,Perch,CGPoint)?
        let targets=[CGPoint(x:r.minX-size*0.24,y:r.maxY),CGPoint(x:r.maxX+size*0.24,y:r.maxY)]
        for surface in spots+bands {
            let shape=surface.shape(size:size)
            for goal in targets {
                let q=shape.area && shape.path.contains(goal) ? goal : shape.closest(goal).point
                let gap=obj.gap(from:q)
                guard gap<=size*0.94,q.y>=r.minY-size*0.15 else{continue}
                let rank=q.distance(goal)+q.distance(p)*0.08+(surface.index == -1 ? -size*0.1:0)
                if best==nil || rank<best!.0 {best=(rank,surface,q)}
            }
        }
        if let b=best{return(b.1,b.2)}
        return nil
    }
}

extension MapView {
    override func rightMouseDown(with event:NSEvent) {
        guard let world=map else{return}
        let click=convert(event.locationInWindow,from:nil),rect=drawingRect
        guard rect.contains(click) else{return}
        let center=CGPoint(x:(click.x-rect.minX)*world.width/rect.width,y:(click.y-rect.minY)*world.height/rect.height)
        let menu=NSMenu()
        for (i,o) in world.objects.enumerated().reversed() where o.source=="manual" && o.box.contains(center) {
            let del=menu.addItem(withTitle:L("Убрать отметку")+" · "+L(o.label),action:#selector(annotate(_:)),keyEquivalent:"")
            del.target=self;del.tag = -(i+1)
        }
        menu.addItem(withTitle:L("Отметить предмет"),action:nil,keyEquivalent:"")
        var groups=[String:NSMenu]()
        for item in Motif.all.sorted(by:{L($0.label).localizedCompare(L($1.label)) == .orderedAscending}) {
            if groups[item.group]==nil {
                let sub=NSMenu(title:L(item.group))
                menu.addItem(withTitle:L(item.group),action:nil,keyEquivalent:"").submenu=sub
                groups[item.group]=sub
            }
            let b=groups[item.group]!.addItem(withTitle:L(item.label),action:#selector(annotate(_:)),keyEquivalent:"")
            b.target=self;b.tag=item.kind;b.representedObject=NSValue(point:center)
            b.toolTip=item.move.title
        }
        NSMenu.popUpContextMenu(menu,with:event,for:self)
    }
    @objc func annotate(_ button:NSMenuItem){
        guard let world=map else{return}
        if button.tag<0 {
            let i = -button.tag-1
            guard world.objects.indices.contains(i), world.objects[i].source=="manual" else{return}
            map?.objects.remove(at:i)
        } else {
            guard let item=Motif.byID[button.tag],let p=(button.representedObject as? NSValue)?.pointValue else{return}
            let d=world.size*0.16
            let a=max(0,p.x-d),b=max(0,p.y-d),c=min(world.width,p.x+d),e=min(world.height,p.y+d)
            let mark=ObjectMask(label:item.label,kind:item.kind,confidence:1,reason:nil,
                                paths:[[[a,b],[c,b],[c,e],[a,e]]],source:"manual")
            map?.objects.append(mark)
        }
        onTags?()
        needsDisplay=true
    }
}

extension VisionLab {
    func saveTags(){
        guard let key=result?.cacheKey,let map=canvas.map else{return}
        let file=Analyzer.cache.appendingPathComponent(key).appendingPathComponent("tags.json")
        do { try JSONEncoder().encode(map.objects.filter{$0.source=="manual"}).write(to:file,options:.atomic) }
        catch {hint.stringValue=L("Не удалось сохранить отметку")}
        if let screen=desktop {onDesktop?(screen,map)}
        objectList(map)
    }
    @objc func inspectObject(_ button:NSButton){
        guard let map=canvas.map,map.objects.indices.contains(button.tag) else{return}
        let item=map.objects[button.tag]
        guard let move=item.move else{return}
        if let monitor=desktop {
            if NSWorkspace.shared.desktopImageURL(for:monitor) != input {loadDesktop();return}
            if onVisit?(monitor,map,button.tag)==true {window.orderOut(nil);return}
        }
        if let (place,point)=map.visit(button.tag,from:item.box.origin){
            if let i=map.spots.firstIndex(where:{$0.index==place.index && $0.y==place.y}) {
                canvas.pick(i);canvas.overridePoint=point
            }
        }
        canvas.showMasks=true;canvas.onMasks?()
        canvas.needsDisplay=true
        hint.stringValue=desktop == nil ? L(item.label)+" → "+move.title+". "+L("Для запуска выберите «Мои обои».") :
            L("Нет безопасного места рядом. Нажмите «Точка / путь» и укажите место рядом с предметом.")
    }
}

extension KittenView {
    func footPosition()->CGPoint {
        guard let w=window else{return .zero}
        return CGPoint(x:w.frame.minX+pawX,y:w.frame.minY+bounds.height*contactRatio)
    }
    func objectMenu(_ menu:NSMenu) {
        let parent=menu.addItem(withTitle:L("Предметы на обоях"),action:nil,keyEquivalent:"")
        let sub=NSMenu(title:parent.title);parent.submenu=sub
        let open=sub.addItem(withTitle:L("Открыть карту и отметить предмет…"),action:#selector(selectAction(_:)),keyEquivalent:"")
        open.tag=13;open.target=self
        guard let d=desk,let screen=window?.screen,screen.frame==d.frame else{return}
        sub.addItem(.separator())
        var counts=[String:Int]()
        for (i,object) in d.map.objects.enumerated() {
            guard let move=object.move else{continue}
            counts[object.label,default:0]+=1
            let suffix=counts[object.label]!>1 ? " \(counts[object.label]!)" : ""
            let label=L(object.label)+suffix+"  ·  "+move.title
            let b=sub.addItem(withTitle:label,action:#selector(useObject(_:)),keyEquivalent:"")
            b.target=self;b.tag=i
        }
    }
    @objc func useObject(_ sender:NSMenuItem) {
        guard let w=window,let screen=w.screen else{return}
        if let d=desk,deskURL==NSWorkspace.shared.desktopImageURL(for:screen),
           interact(with:sender.tag,in:d.map,on:screen){return}
        lab.open(on:screen,size:bounds.width,wallpaper:true)
        lab.hint.stringValue=L("Для действия укажите место рядом с предметом и нажмите на его название.")
    }
    func interact(with index:Int,in world:World,on screen:NSScreen)->Bool {
        guard !airborne,window != nil,world.objects.indices.contains(index),
              let move=world.objects[index].move else{return false}
        let marker=world.objects[index]
        let projected=Desk(map:world,frame:screen.frame)
        let foot=footPosition(),current=projected.pixel(foot)
        let close=marker.gap(from:current)<world.size*0.48 && screen.frame.contains(foot)
        func remember(){
            lastObject=index
            lastEncounter=ProcessInfo.processInfo.systemUptime
        }
        if close && ledges.attached==nil && journey==nil {
            remember()
            if !action.moving && abs(marker.box.midX-current.x)>world.size*0.09 && mirror != (marker.box.midX>current.x) {
                travel(to:foot,along:perch?.shape,pose:move,faceRight:!mirror,scale:visualScale)
            } else {request(move)}
            return true
        }
        guard let (place,point)=world.visit(index,from:current) else{return false}
        remember()
        attach(world,screen:screen)
        travel(to:projected.project(point),along:projected.route(place),pose:move,
               faceRight:marker.box.midX>point.x,scale:world.scale(at:point))
        return true
    }
    func noticeObject()->Bool {
        guard let screen=window?.screen,ledges.attached==nil else{return false}
        let now=ProcessInfo.processInfo.systemUptime
        guard now-lastEncounter>50 else{return false}
        if desk==nil || desk?.frame != screen.frame || deskURL != NSWorkspace.shared.desktopImageURL(for:screen) {
            prepare(screen);return false
        }
        guard let d=desk else{return false}
        // Only visible wallpaper cues are candidates for unattended visits.
        ledges.refresh(force:true)
        let foot=d.pixel(footPosition())
        var candidates=[(CGFloat,Int)]()
        for (i,o) in d.map.objects.enumerated() {
            guard let move=o.move,move != .sleep,i != lastObject || now-lastEncounter>65 else{continue}
            let r=o.box
            let point=d.project(CGPoint(x:r.midX,y:r.midY))
            if ledges.cache.contains(where:{$0.rect.contains(point)}) {continue}
            if o.source=="region" && o.confidence<0.62 {continue}
            let distance=o.gap(from:foot)
            if let manual=perch, distance>d.map.size*0.48 {
                if !manual.mobile || d.map.spots.contains(where:{$0.index == -1 && d.route($0).points==manual.shape.points}) {continue}
            }
            let bonus=([Action.typing,.call,.sniff,.read,.shades,.beg].contains(move) ? 0.7 : 0.0)+(o.source=="manual" ? 1.0:0)
            candidates.append((distance/d.map.size-CGFloat(bonus)+CGFloat.random(in:0...0.45),i))
        }
        for (_,i) in candidates.sorted(by:{$0.0<$1.0}) {
            if interact(with:i,in:d.map,on:screen){return true}
        }
        return false
    }
}
