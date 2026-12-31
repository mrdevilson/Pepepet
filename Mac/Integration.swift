import Cocoa

// These test windows belong to this process. User windows are never changed.
func checkLedges(_ view:KittenView,_ panel:NSPanel) {
    let area=NSScreen.main!.visibleFrame
    let suite="test.windows."+UUID().uuidString
    view.layerDefaults=UserDefaults(suiteName:suite)!
    defer {view.layerDefaults.removePersistentDomain(forName:suite)}
    view.useLayer(.front)
    view.ledges.disabled=false
    view.autonomous=false
    PetStyle.mint = !CommandLine.arguments.contains("--orange")
    let box=NSRect(x:area.midX-260,y:area.midY-180,width:520,height:222)
    let sample=NSWindow(contentRect:box,styleMask:[.titled,.miniaturizable,.closable,.resizable],backing:.buffered,defer:false)
    sample.title="Проверка опоры Мяты"
    sample.isReleasedWhenClosed=false
    sample.orderFrontRegardless()
    defer {sample.close()}
    view.ledges.testIDs=[CGWindowID(sample.windowNumber)]
    func wait(_ seconds:Double=0.14){
        RunLoop.current.run(until:Date().addingTimeInterval(seconds))
        view.ledges.refresh(force:true)
    }
    wait()
    let edges=view.availableEdges(refresh:true)
    guard let first=edges.first else{print("No visible edge",view.ledges.cache);exit(1)}
    print("Ledge",first.left,first.right,first.y)
    let cover=WindowBox(id:123,pid:0,rect:CGRect(x:box.midX-12,y:first.y-20,width:24,height:100))
    let split=Ledge.edges([cover,first.box],area:area,size:150)
    precondition(split.count==2 && !split.contains{$0.left<=box.midX && $0.right>=box.midX})
    func mount(){
        precondition(view.jumpToWindow())
        guard let journey=view.journey else{preconditionFailure("Missing trip")}
        precondition(journey.frames.contains{$0.name.hasPrefix("Climb")})
        precondition(journey.frames.contains{$0.name.hasPrefix("Mount")})
        checkTrip(view)
        precondition(view.ledges.attached != nil && view.perch != nil)
        precondition(abs(view.footPosition().y-sample.frame.maxY+4)<1.5)
        let initial=view.footPosition()
        for d in [150,220,310,220] {
            view.resizePet(to:CGFloat(d))
            view.tick()
            precondition(view.ledges.attached?.box.id==first.box.id)
            precondition(abs(view.footPosition().y-sample.frame.maxY+4)<1.5)
        }
        precondition(abs(initial.x-view.footPosition().x)<2)
        print("Climb and 220→150→220→310→220 OK")
    }
    let dropX=(first.left+first.right)*0.5
    panel.setFrameOrigin(CGPoint(x:dropX-view.pawX,y:first.y+65))
    view.beginFall()
    for _ in 0..<20 {view.lastStep-=0.05;view.tick()}
    precondition(view.ledges.attached?.box.id == first.box.id)
    view.start(.sleep)
    for _ in 0..<12 {view.tick()}
    for size in [150,220] {
        view.resizePet(to:CGFloat(size))
        view.tick()
        precondition(abs(view.footPosition().y-sample.frame.maxY+4)<1.5)
    }
    view.leaveWindow()
    precondition(view.ledges.landing==nil)
    for _ in 0..<25 {view.lastStep-=0.05;view.tick()}
    print("Drag onto ledge, sleep and leave OK")
    mount()
    let before=view.footPosition()
    sample.setFrameOrigin(NSPoint(x:sample.frame.minX-47,y:sample.frame.minY+37))
    wait();view.tick()
    precondition(abs(view.footPosition().y-before.y-37)<2)
    precondition(abs(view.footPosition().x-before.x+47)<2)
    sample.setContentSize(NSSize(width:413,height:210))
    wait();view.tick()
    view.start(.walk)
    for _ in 0..<140 {
        view.tick()
        guard let e=view.ledges.attached,let p=view.perch?.point else{exit(2)}
        precondition(p.x>=e.left-0.01 && p.x<=e.right+0.01 && abs(p.y-e.y)<1)
    }
    print("Window jump, move, resize and edge walk OK")
    sample.miniaturize(nil)
    for _ in 0..<24 {
        wait(0.10)
        if sample.isMiniaturized && view.ledges.cache.isEmpty {break}
    }
    view.tick()
    precondition(sample.isMiniaturized && view.ledges.attached==nil && view.falling != nil)
    for _ in 0..<35 {view.lastStep-=0.05;view.tick()}
    precondition(view.falling==nil)
    print("Minimize and fall OK")
    sample.deminiaturize(nil);sample.orderFrontRegardless()
    for _ in 0..<18 {
        wait(0.12)
        if !sample.isMiniaturized && !view.availableEdges(refresh:true).isEmpty {break}
    }
    wait(0.24)
    mount()
    sample.close()
    for _ in 0..<15 {
        wait(0.10)
        if view.ledges.cache.isEmpty {break}
    }
    view.tick()
    precondition(view.falling != nil && view.ledges.attached==nil)
    print("Close and fall OK")
}

func checkInteractions(_ view:KittenView,_ lab:VisionLab){
    PetStyle.mint = !CommandLine.arguments.contains("--orange")
    view.autonomous=false
    lab.loadExample()
    let deadline=Date().addingTimeInterval(20)
    while lab.loading && Date()<deadline {RunLoop.current.run(until:Date().addingTimeInterval(0.05))}
    guard var map=lab.canvas.map,let table=map.spots.first(where:{map.objects[$0.index].kind==67}) else{exit(1)}
    precondition(Motif.all.count==160 && Motif.all.allSatisfy{Action(rawValue:$0.action) != nil})
    let screen=NSScreen.main!
    let desk=Desk(map:map,frame:screen.frame)
    let target=desk.project(table.anchor)
    let x=table.landing+map.size*0.27,y=table.y-8
    let extras:[(String,Action)]=[("Книга",.read),("Солнце",.shades),("Пляж",.shades),("Пицца",.beg)]
    let commands=[(73,Action.typing),(77,.call),(64,.sniff)]+extras.map{label,move in (Motif.all.first{$0.label==label}!.kind,move)}
    for (kind,expected) in commands {
        let item=Motif.byID[kind]!
        let mark=ObjectMask(label:item.label,kind:kind,confidence:1,reason:nil,paths:[[[x,y],[x+50,y-90],[x+50,y],[x,y]]],source:"manual")
        map.objects.append(mark)
        view.window!.setFrameOrigin(CGPoint(x:target.x-view.pawX,y:target.y-view.bounds.height*0.11))
        view.attach(map,screen:screen)
        view.start(.idle)
        precondition(view.interact(with:map.objects.count-1,in:map,on:screen))
        checkTrip(view)
        for _ in 0..<15 {view.tick()}
        precondition(view.action==expected)
        print(item.label,view.action.rawValue,"OK")
    }
    let spot=map.spots.first(where:{map.objects[$0.index].kind==63})!
    let start=desk.project(CGPoint(x:spot.left+map.size*0.21,y:spot.y))
    let corner=spot.right
    map.objects.append(ObjectMask(label:"Цветы",kind:Motif.all.first{$0.label=="Цветы"}!.kind,confidence:1,reason:nil,
        paths:[[[corner,spot.y],[corner+12,spot.y-60],[corner+27,spot.y]]],source:"manual"))
    view.window!.setFrameOrigin(CGPoint(x:start.x-view.pawX,y:start.y-view.bounds.height*0.11))
    precondition(view.interact(with:map.objects.count-1,in:map,on:screen))
    precondition(view.journey?.frames.contains{$0.name.hasPrefix("Walk") || $0.name.hasPrefix("Run")} == true)
    checkTrip(view)
    for _ in 0..<950 {
        view.tick()
        if view.action == .sniff {break}
    }
    precondition(view.action == .sniff && view.footPosition().distance(start)>80)
    print("Walk to flowers and sniff OK")
}

func checkTrip(_ view:KittenView){
    guard let plan=view.journey else{return}
    var last=view.window!.frame.origin
    var largest:CGFloat=0
    for _ in plan.frames.indices {
        view.tick()
        let point=view.window!.frame.origin
        largest=max(largest,point.distance(last))
        last=point
    }
    precondition(view.journey == nil)
    precondition(largest<view.bounds.width*0.10,"Step too large: \(largest)")
    precondition(view.footPosition().distance(plan.point)<1.6,"Wrong contact")
    print(plan.frames.count,"frames, max displacement",largest)
}

func checkBehavior(_ view:KittenView,_ lab:VisionLab) {
    let suite="test.pepepet."+UUID().uuidString
    view.layerDefaults=UserDefaults(suiteName:suite)!
    defer {view.layerDefaults.removePersistentDomain(forName:suite)}
    view.ledges.testIDs=[]
    lab.loadExample()
    let deadline=Date().addingTimeInterval(20)
    while lab.loading && Date()<deadline {RunLoop.current.run(until:Date().addingTimeInterval(0.05))}
    precondition(lab.canvas.map != nil)
    let original=lab.canvas.selected
    for (i,language) in Language.allCases.enumerated(){
        let menu=NSMenu()
        view.populate(menu)
        let settings=menu.item(withTitle:L("Настройки"))!.submenu!
        view.selectAction(settings.item(at:0)!.submenu!.item(withTag:500+i)!)
        precondition(Language.current==language && view.layerDefaults.string(forKey:"language")==language.rawValue)
        precondition(lab.canvas.selected==original && lab.summary.stringValue==L(lab.canvas.map!.scene))
        for mint in [true,false] {
            PetStyle.mint=mint
            let result=NSMenu()
            view.populate(result)
            precondition(result.items.filter{!$0.isSeparatorItem}.count==8)
            precondition(result.item(withTitle:L("Размер"))!.submenu!.items.map{$0.tag}==[150,220,310])
            let animations=result.item(withTitle:L("Анимации"))!.submenu!
            let clips=animations.items.flatMap{$0.submenu!.items.map{$0.tag}}
            precondition(clips.count==(mint ? Action.allCases.count-3 : Action.orangeMoves.count))
            precondition(Motif.all.allSatisfy{Language.table[$0.label] != nil && Language.table[$0.group] != nil})
            precondition(Set(Motif.all.map{$0.move}).count==(mint ? 24 : 12))
        }
        print(language.name,lab.title.stringValue,L("Анимации"),Action.read.title,"OK")
    }
    for mint in [true,false] {
        PetStyle.mint=mint
        view.autonomous=true
        view.start(.idle)
        view.remaining=15
        var seen=Set<Action>()
        for _ in 0..<12 {
            let last=view.idlePose
            view.frameNumber=99
            view.tick()
            precondition(view.idlePose != last)
            seen.insert(view.idlePose)
        }
        precondition(seen==Set(Action.idleVariants))
        let menu=NSMenu()
        view.populate(menu)
        view.selectAction(menu.item(withTag:10)!)
        view.lastEncounter=ProcessInfo.processInfo.systemUptime
        precondition(!view.autonomous && view.idlePose == .idle)
        for _ in 0..<11 {
            if view.action == .walk {break}
            view.frameNumber=99
            view.tick()
            precondition(view.idlePose == .idle)
        }
        precondition(view.action == .walk)
        let x=view.window!.frame.minX
        for _ in 0..<75 {view.tick()}
        precondition(abs(view.window!.frame.minX-x)>3)
        view.start(.idle)
        let screen=view.window!.screen!
        let foot=view.footPosition(),p=CGPoint(x:foot.x-screen.frame.minX,y:screen.frame.maxY-foot.y)
        let book=Motif.all.first{$0.label=="Книга"}!
        let mark=ObjectMask(label:book.label,kind:book.kind,confidence:1,reason:nil,paths:[[[p.x-10,p.y-12],[p.x+10,p.y+10]]],source:"region")
        let map=World(width:screen.frame.width,height:screen.frame.height,size:view.bounds.width,share:1,scene:"Спортзал",rawScene:"Спортзал",objects:[mark],proximity:[],bands:[],spots:[],ms:0,peak:0)
        view.attach(map,screen:screen)
        view.lastEncounter = -100
        view.frameNumber=99
        view.remaining=1
        view.tick()
        precondition(view.action == .read && !view.autonomous)
        view.request(.shades)
        precondition(view.action == .shades)
        print(mint ? "Mint":"Pirog","idle shuffle, walks, object-only and manual commands OK")
    }
}
