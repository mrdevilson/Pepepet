import Cocoa
import QuartzCore
import ImageIO

enum Action: String, CaseIterable {
    case idle = "Idle", walk = "Walk", sit = "Sit", wave = "Wave"
    case sleep = "Sleep", stretch = "Stretch", jump = "Jump", pet = "Pet"
    case held = "Held"
    case lift = "Lift"
    case squirm = "Squirm"
    case fall = "Fall"
    case land = "Land"
    case run = "Run"
    case sneak = "Sneak"
    case pounce = "Pounce"
    case ball = "Ball"
    case butterfly = "Butterfly"
    case mouse = "Mouse"
    case chaseTail = "ChaseTail"
    case roll = "Roll"
    case beg = "Beg"
    case knead = "Knead"
    case wash = "Wash"
    case scratch = "Scratch"
    case shake = "Shake"
    case sneeze = "Sneeze"
    case startle = "Startle"
    case sniff = "Sniff"
    case dance = "Dance"
    case typing = "Typing", call = "Call"
    case reach="Reach", climb="Climb", mount="Mount"
    case idleListen="IdleListen", idleDoze="IdleDoze", idleTail="IdleTail", idlePaws="IdlePaws"
    case read="Read", shades="Shades"
    static let idleVariants:[Action]=[.idle,.idleListen,.idleDoze,.idleTail,.idlePaws]
    private struct Entry:Decodable { let name,title:String; let frames, fps, entry, exit:Int; let speed:CGFloat }
    private static let catalog:[String:Entry] = {
        let url=Bundle.main.url(forResource:"actions",withExtension:"json")!
        let entries=try! JSONDecoder().decode([Entry].self,from:Data(contentsOf:url))
        precondition(entries.count==allCases.count && entries.map(\.name)==allCases.map(\.rawValue))
        return Dictionary(uniqueKeysWithValues:entries.map{($0.name,$0)})
    }()
    var index:Int { Action.allCases.firstIndex(of:self)! }
    var length:Int { !PetStyle.mint && self == .walk ? 20 : Self.catalog[rawValue]!.frames }
    var intro:Int {PetStyle.mint && moving ? Self.catalog[rawValue]!.entry : 10}
    var outro:Int {Self.catalog[rawValue]!.exit}
    var fps:Int {Self.catalog[rawValue]!.fps}
    var title:String { L(Self.catalog[rawValue]!.title) }
    var moving:Bool { self == .walk || self == .run || self == .sneak }
    var speed:CGFloat { PetStyle.mint ? Self.catalog[rawValue]!.speed : 0.012 }
    var transition:Bool { self == .sit || moving || self == .sleep }
    static let orangeMoves=Array(allCases.prefix(8))+[Action.sniff,.typing,.call,.read,.shades,.beg,.idleListen,.idleDoze,.idleTail,.idlePaws]
    static let sections:[(String,[Action])] = [
        ("Предметы", [.typing,.call,.read,.shades]),
        ("В простое",idleVariants),
        ("Движение", [.walk,.run,.sneak,.jump,.pounce,.roll]),
        ("Игры", [.ball,.mouse,.butterfly,.chaseTail,.dance]),
        ("Отдых и уход", [.sit,.sleep,.stretch,.knead,.wash,.scratch]),
        ("Реакции", [.pet,.wave,.beg,.sniff,.startle,.sneeze,.shake]),
        ("Подхват и падение", [.lift,.held,.squirm,.fall,.land])
    ]
    func frame(_ n: Int) -> String {
        rawValue + (n < 0 ? "In" : "") + String(format:"%03d", n < 0 ? intro+n : n)
    }
}

// Keep a single decoded frame. A low-resolution alpha mask lets clicks pass through empty pixels.
final class KittenView: NSView {
    var action = Action.idle
    var frameNumber = 0
    var freeX:CGFloat=0
    var turnFrame:Int?
    var stopSlot:Int?
    var brakeRatio:CGFloat=1
    static func idleCycles()->Int {Int.random(in:5...10)}
    var remaining = KittenView.idleCycles()
    var exiting = false
    var next: Action?
    var autonomous = !UserDefaults.standard.bool(forKey:"objectsOnly")
    var idlePose=Action.idle
    private var idleBag=[Action]()
    func varyRest(){
        guard autonomous else{idlePose = .idle;return}
        if idleBag.isEmpty {
            idleBag=Action.idleVariants.shuffled()
        }
        if idleBag.last==idlePose {
            if idleBag.count>1 {idleBag.swapAt(0,idleBag.count-1)}
            else {
                // A manual interruption can leave one already-played pose.
                idleBag=Action.idleVariants.filter{$0 != idlePose}.shuffled()
            }
        }
        idlePose=idleBag.removeLast()
    }
    var layerDefaults=UserDefaults.standard
    var journey:Journey?
    var activeJourney:Bool { journey != nil && !airborne }
    var lastEncounter:TimeInterval = -100
    var lastObject:Int?
    let ledges=WindowMap()
    var perch:Walker?
    var baseline:CGFloat?
    var desk:Desk?
    var deskURL:URL?
    var analysisID=UUID()
    var loadingFrame:CGRect?
    var releaseTime:TimeInterval?
    var falling:Fall?
    var lastStep:TimeInterval=0
    lazy var indicator=DropMarker.makeWindow()
    var heldFrame=0
    var downAt:TimeInterval=0
    var carryMove:Action = .lift
    var heldCycles=0
    var lastMouse=CGPoint.zero
    var swing:CGFloat=0
    var swingSpeed:CGFloat=0
    var airborneFrame:String {
        guard PetStyle.mint else{return Action.held.frame(heldFrame%Action.held.length)}
        if let motion=falling {
            let fraction=min(1,motion.elapsed/motion.duration)
            return Action.fall.frame(Int(fraction*CGFloat(Action.fall.length-1)))
        }
        return carryMove.frame(heldFrame)
    }
    var visualScale:CGFloat=1
    var airborne:Bool {dragged || falling != nil || releaseTime != nil}
    var targetScale:CGFloat=1
    var surroundings:String?
    func releasePerch(){
        journey=nil;ledges.attached=nil;ledges.landing=nil
        perch=nil;baseline=nil;falling=nil;releaseTime=nil;targetScale=1
    }
    func place(on screen:NSScreen,world:World,spot:Perch,at anchor:CGPoint,sleeping:Bool){
        attach(world,screen:screen)
        guard let scene=desk else{return}
        travel(to:scene.project(anchor),along:scene.route(spot),pose:sleeping ? .sleep : .sit,
               scale:spot.index == -2 ? 1 : world.scale(at:anchor))
    }
    var mirror = false
    var clicks = 0
    var down: NSPoint?
    var origin = NSPoint.zero
    var dragged = false
    var photo: CGImage?
    let mask = CGContext(data:nil,width:128,height:128,bitsPerComponent:8,bytesPerRow:128,space:CGColorSpaceCreateDeviceGray(),bitmapInfo:CGImageAlphaInfo.alphaOnly.rawValue)!
    override func acceptsFirstMouse(for event: NSEvent?) -> Bool { true }

    func renderFrame(){
        let name = spriteName
        guard let url=PetStyle.image(name),
              let source=CGImageSourceCreateWithURL(url as CFURL,nil),
              let image=CGImageSourceCreateImageAtIndex(source,0,[kCGImageSourceShouldCacheImmediately:true] as CFDictionary)
        else { fatalError("Missing frame "+name) }
        photo=image
        mask.setBlendMode(.copy)
        mask.clear(CGRect(x:0,y:0,width:128,height:128))
        mask.draw(image,in:spriteRect(128))
        needsDisplay=true
        if let win=window, down == nil {
            let p=win.mouseLocationOutsideOfEventStream
            let x=Int((mirror ? bounds.width-p.x : p.x)*128/bounds.width)
            let y=127-Int(p.y*128/bounds.height)
            let hit=(0..<128).contains(x) && (0..<128).contains(y) &&
                mask.data!.load(fromByteOffset:y*128+x,as:UInt8.self)>28
            if win.ignoresMouseEvents == hit {win.ignoresMouseEvents = !hit}
        }
    }

    // Scaling about the paws keeps contact fixed. The same transform drives hit testing.
    func spriteRect(_ d:CGFloat)->CGRect{
        let v=visualScale
        let anchor=contactRatio
        return CGRect(x:d*0.42*(1-v),y:d*anchor*(1-v),width:d*v,height:d*v)
    }
    override func draw(_ dirtyRect: NSRect){
        guard let ctx=NSGraphicsContext.current?.cgContext, let image=photo else {return}
        ctx.clear(bounds)
        ctx.saveGState()
        if dragged && PetStyle.mint {
            ctx.translateBy(x:bounds.midX,y:bounds.height*0.78)
            ctx.rotate(by:swing)
            ctx.translateBy(x:-bounds.midX,y:-bounds.height*0.78)
        }
        if mirror {ctx.translateBy(x:bounds.width,y:0);ctx.scaleBy(x:-1,y:1)}
        let sprite=spriteRect(bounds.width)
        let h=sprite.width/448
        let jump=action == .jump ? max(0,1-pow((Double(frameNumber)/30-0.49)/0.267,2)):0
        ctx.saveGState()
        ctx.translateBy(x:sprite.minX+215*h,y:sprite.minY+63*h)
        ctx.scaleBy(x:163*h,y:27*h)
        let gradient=CGGradient(colorsSpace:CGColorSpaceCreateDeviceRGB(),
            colors:[NSColor.black.withAlphaComponent(0.21-0.12*jump).cgColor,NSColor.clear.cgColor] as CFArray,locations:[0,1])!
        if !airborne && (journey?.current.supported ?? true) && ![Action.held,.squirm,.lift,.fall].contains(action) {ctx.drawRadialGradient(gradient,startCenter:.zero,startRadius:0,endCenter:.zero,endRadius:1,options:[])}
        ctx.restoreGState()
        ctx.interpolationQuality = .high
        ctx.draw(image,in:sprite)
        ctx.restoreGState()
    }

    func start(_ move: Action){
        action=move
        idlePose = .idle
        frameNumber=move.transition ? -move.intro : 0
        stopSlot=nil;turnFrame=nil;next=nil
        exiting=false
        remaining = move.moving ? (move == .run ? 6 : move == .walk ? 5 : 3) : move == .idle ? KittenView.idleCycles() : 1
        if move.moving, let win=window, let area=win.screen?.visibleFrame {
            freeX=win.frame.minX
            var faceRight=win.frame.midX < area.midX
            if perch != nil {
                perch?.begin()
                if var route=perch {
                    let origin=route.point
                    _=route.step(min(12,bounds.width*0.05))
                    let delta=route.point.x-origin.x
                    faceRight=abs(delta)>0.3 ? delta>0 : mirror
                }
            }
            if PetStyle.mint && mirror != faceRight {turnFrame=0}
            else {mirror=faceRight}
        }
    }
    func request(_ move:Action){
        if journey != nil {releasePerch()}
        if fluid {
            next=move
            return
        }
        if action.transition {
            next=move
            if !exiting {
                exiting=true
                frameNumber=frameNumber<0 ? frameNumber : -1
            }
        } else { start(move) }
    }
    func tick(){
        if PetStyle.mint && down != nil && !dragged && ProcessInfo.processInfo.systemUptime-downAt>0.26 {takeHold()}
        if !airborne && down==nil {followWindow()}
        if airborneTick() || advanceJourney() {return}
        if let edge=ledges.attached,let screen=window?.screen {targetScale=fittedWidth(for:edge,on:screen)/bounds.width}
        else if let p=perch?.point,let surface=desk {
            targetScale=surface.scale(at:p)
        }
        visualScale+=(targetScale-visualScale)*(fluid ? 0.102 : 0.22)
        if fluid {gaitTick();return}
        if let y=baseline,let win=window,down==nil {
            let offset=bounds.width*contactRatio
            if abs(win.frame.minY-y+offset)>0.5 {win.setFrameOrigin(NSPoint(x:win.frame.minX,y:y-offset))}
        }
        renderFrame()
        if exiting {
            if frameNumber == -10 {start(next ?? .idle);next=nil}
            else {frameNumber -= 1}
            return
        }
        if action.moving && frameNumber>=0 && down == nil, let win=window, let area=win.screen?.visibleFrame {
            if var walker=perch {
                let last=walker.point
                let walking=walker.step(bounds.width*action.speed*visualScale)
                let p=walker.point
                perch=walker
                if abs(p.x-last.x)>0.15 {mirror=p.x>last.x}
                baseline=p.y
                win.setFrameOrigin(CGPoint(x:p.x-bounds.width*(mirror ? 0.58 : 0.42),
                                           y:p.y-bounds.width*0.11))
                if !walking {request(.idle);return}
            } else {
                let x=freeX+(mirror ? 1 : -1)*bounds.width*action.speed*visualScale
                if x < area.minX || x+bounds.width > area.maxX {request(.idle);return}
                freeX=x
                win.setFrameOrigin(NSPoint(x:x,y:win.frame.minY))
            }
        }
        frameNumber += 1
        if frameNumber<action.length {return}
        frameNumber=0
        if action == .sleep {return}
        remaining -= 1
        if remaining>0 {
            if action == .idle {varyRest()}
            return
        }
        if PetStyle.mint {
            switch action {
            case .lift: start(.held);return
            case .held,.squirm: start(.fall);return
            case .fall: start(.land);return
            default:break
            }
        }
        if action == .idle && down == nil {
            if !autonomous {
                if noticeObject(){return}
                start(perch?.mobile == false ? .idle : .walk)
                return
            }
            if ledges.attached != nil && Int.random(in:0..<3) != 0 {start(.walk);return}
            if ledges.attached==nil && Int.random(in:0..<4)==0 && jumpToWindow(){return}
            if noticeObject(){return}
            var choices:[Action]=[.walk,.sit,.stretch,.wave,.walk]
            if PetStyle.mint {
                choices += [.run,.sneak,.ball,.butterfly,.mouse,.dance,.roll,.pounce,.beg,
                            .knead,.wash,.scratch,.shake,.sniff,.sneeze,.chaseTail,.startle]
            }
            if surroundings=="Спортзал" {
                choices=PetStyle.mint ? [.run,.stretch,.dance,.jump,.pounce,.ball] : [.stretch,.jump,.stretch,.walk]
            }
            if surroundings=="Спальня" {
                choices=PetStyle.mint ? [.sit,.stretch,.knead,.wash,.sniff,.sneak] : [.sit,.stretch,.sit,.wave]
            }
            if let walker=perch,!walker.mobile {choices.removeAll{$0.moving}}
            start(choices.randomElement()!)
        } else {request(.idle)}
    }

    func takeHold(){
        guard down != nil && !dragged else{return}
        dragged=true
        carryMove = .lift;heldCycles=0;heldFrame=0
        lastMouse=NSEvent.mouseLocation
        swing=0;swingSpeed=0
        releasePerch()
        if let screen=window?.screen {prepare(screen)}
        followMouse()
        renderFrame()
    }
    func followMouse(){
        guard let p=down,let win=window else{return}
        let now=NSEvent.mouseLocation
        let original=CGPoint(x:origin.x+now.x-p.x,y:origin.y+now.y-p.y)
        if PetStyle.mint {
            let t=carryMove == .lift ? min(1,CGFloat(heldFrame)/CGFloat(Action.lift.length-1)) : 1
            let grip=CGPoint(x:now.x-bounds.midX,y:now.y-bounds.height*0.78)
            win.setFrameOrigin(original.toward(grip,t*t*(3-2*t)))
            swingSpeed=max(-0.09,min(0.09,swingSpeed-(now.x-lastMouse.x)*0.0017))
            lastMouse=now
        } else {win.setFrameOrigin(original)}
        if let screen=win.screen,desk?.frame != screen.frame {prepare(screen)}
    }
    override func mouseDown(with event: NSEvent){
        downAt=ProcessInfo.processInfo.systemUptime
        down=NSEvent.mouseLocation
        origin=window!.frame.origin
        dragged=false
    }
    override func mouseDragged(with event:NSEvent){
        guard let p=down else {return}
        let now=NSEvent.mouseLocation
        if hypot(now.x-p.x,now.y-p.y)>3 {takeHold()}
        if dragged {followMouse()}
    }
    override func mouseUp(with event:NSEvent){
        down=nil
        if dragged {
            dragged=false;fit()
            if let screen=window?.screen {prepare(screen)}
            releaseTime=ProcessInfo.processInfo.systemUptime
            return
        }
        if airborne {return}
        if action == .sleep {request(autonomous ? .stretch : .idle);return}
        if !autonomous {
            if journey == nil && !action.moving {_ = noticeObject()}
            return
        }
        let reactions:[Action]=PetStyle.mint ? [.pet,.wave,.ball,.jump,.butterfly,.beg,.knead,.mouse,.dance] : [.pet,.wave,.jump,.stretch]
        request(reactions[clicks%reactions.count])
        clicks += 1
    }
    func fit(){
        guard let w=window,let area=(w.screen ?? NSScreen.main)?.visibleFrame else {return}
        let d=w.frame.width
        w.setFrameOrigin(NSPoint(x:max(area.minX,min(w.frame.minX,area.maxX-d)),
            y:max(area.minY-0.07*d,min(w.frame.minY,area.maxY-d))))
    }
    override func rightMouseDown(with event:NSEvent){
        let menu=NSMenu()
        populate(menu)
        NSMenu.popUpContextMenu(menu,with:event,for:self)
    }
    func populate(_ menu:NSMenu){
        func submenu(_ title:String,_ parent:NSMenu)->NSMenu {
            let result=NSMenu(title:title)
            parent.addItem(withTitle:title,action:nil,keyEquivalent:"").submenu=result
            return result
        }
        @discardableResult
        func item(_ parent:NSMenu,_ title:String,_ tag:Int,_ on:Bool=false)->NSMenuItem {
            let button=parent.addItem(withTitle:title,action:#selector(selectAction(_:)),keyEquivalent:"")
            button.target=self
            button.tag=tag
            button.state=on ? .on : .off
            return button
        }
        let pets=submenu(L("Питомец"),menu)
        item(pets,L("Пирожок · рыжий кот"),14,!PetStyle.mint)
        item(pets,L("Мята · кот-лягушка"),15,PetStyle.mint)
        let sizes=submenu(L("Размер"),menu)
        for size in [150,220,310] {item(sizes,String(size),size,Int(bounds.width)==size)}
        let animations=submenu(L("Анимации"),menu)
        for (title,group) in Action.sections {
            let options=group.filter {PetStyle.mint || Action.orangeMoves.contains($0)}
            if options.isEmpty {continue}
            let sub=submenu(L(title),animations)
            for move in options {item(sub,move.title,1000+move.index,(action == .idle ? idlePose : action)==move)}
        }
        objectMenu(menu)
        windowCommands(submenu(L("Окна"),menu))
        menu.addItem(.separator())
        item(menu,L("Самостоятельные действия"),10,autonomous).toolTip=L("Если отключить, останутся прогулки и реакции на предметы.")
        let settings=submenu(L("Настройки"),menu)
        let languages=submenu(L("Язык"),settings)
        for (i,lang) in Language.allCases.enumerated() {
            item(languages,lang.name,500+i,lang == Language.current)
        }
        settings.addItem(.separator())
        for layer in PetLayer.allCases {
            item(settings,layer.title,40+layer.rawValue,PetLayer.read(layerDefaults)==layer)
        }
        settings.addItem(.separator())
        item(settings,L("Перспектива"),16,PetStyle.perspective)
        item(settings,L("Зрение · карта обоев…"),12)
        menu.addItem(.separator())
        item(menu,L("Закрыть Pepepet"),11)
    }
    @objc func selectAction(_ sender:NSMenuItem){
        switch sender.tag {
        case 40,41: useLayer(PetLayer(rawValue:sender.tag-40)!)
        case 10:
            autonomous.toggle()
            layerDefaults.set(!autonomous,forKey:"objectsOnly")
            if !autonomous && !airborne && journey == nil && action != .walk {
                request(.idle)
            }
        case 500..<(500+Language.allCases.count):
            Language.current=Language.allCases[sender.tag-500]
            layerDefaults.set(Language.current.rawValue,forKey:"language")
            lab.refreshLanguage()
        case 11: NSApp.terminate(nil)
        case 12,13: lab.open(on:window?.screen,size:bounds.width,wallpaper:sender.tag==13)
        case 14,15:
            if journey != nil {releasePerch()}
            start(.idle);next=nil
            PetStyle.mint=sender.tag==15
            UserDefaults.standard.set(PetStyle.mint,forKey:"mintCat")
            lab.canvas.needsDisplay=true
            renderFrame()
        case 16:
            PetStyle.perspective.toggle()
            UserDefaults.standard.set(!PetStyle.perspective,forKey:"flatScale")
            lab.canvas.needsDisplay=true
        case 150...310:
            resizePet(to:CGFloat(sender.tag))
        default: request(Action.allCases[sender.tag-1000])
        }
    }
}

// Carry over only this pet's preferences, once, when updating from Pirog.
let app=NSApplication.shared
if !CommandLine.arguments.contains(where:{$0.hasSuffix("-test")}) {
    let prefs=UserDefaults.standard
    if !prefs.bool(forKey:"convertedPreferences") {
        let previous=prefs.persistentDomain(forName:"local.cat.pirog") ?? [:]
        for key in ["mintCat","flatScale",PetLayer.key,"ignoreWindowEdges"] where prefs.object(forKey:key)==nil {
            if let value=previous[key] {prefs.set(value,forKey:key)}
        }
        prefs.set(true,forKey:"convertedPreferences")
    }
}
app.setActivationPolicy(.accessory)
let d:CGFloat=220
let view=KittenView(frame:NSRect(x:0,y:0,width:d,height:d))
view.ledges.disabled=CommandLine.arguments.contains(where:{$0.hasSuffix("-test")})
if CommandLine.arguments.contains("--test"){
    for skin in [false,true] {
        PetStyle.mint=skin
        for i in 0..<40 {precondition(PetStyle.image(String(format:"Held%03d",i)) != nil)}
        let available=skin ? Action.allCases : Action.orangeMoves
        let menuMoves=Action.sections.flatMap{$0.1}
        precondition(menuMoves.count==Action.allCases.count-3 && Set(menuMoves+[.reach,.climb,.mount])==Set(Action.allCases))
        view.autonomous=false
        for move in available {
            view.start(move)
            for frame in view.frameNumber..<move.length {
                view.frameNumber=frame
                autoreleasepool{view.renderFrame()}
            }
            if view.fluid {
                for i in 0..<8 {
                    view.stopSlot=i
                    for frame in 0..<move.outro {
                        view.frameNumber=frame
                        autoreleasepool{view.renderFrame()}
                    }
                }
            }
            print(skin ? "Mint":"Pirog",move.rawValue,"OK")
        }
    }
    exit(0)
}
let area=NSScreen.main!.visibleFrame
let panel=NSPanel(contentRect:NSRect(x:area.maxX-d-70,y:area.minY-12,width:d,height:d),
    styleMask:[.borderless,.nonactivatingPanel],backing:.buffered,defer:false)
panel.isOpaque=false
panel.backgroundColor = .clear
panel.hidesOnDeactivate=false
panel.hasShadow=false
panel.contentView=view
view.useLayer(PetLayer.read(),save:false)
view.renderFrame()
if CommandLine.arguments.contains("--layer-test"){
    let suite="local.cat.test."+UUID().uuidString
    view.layerDefaults=UserDefaults(suiteName:suite)!
    let ordinary=NSPanel(contentRect:panel.frame,styleMask:[.borderless,.nonactivatingPanel],backing:.buffered,defer:false)
    ordinary.level = .normal
    ordinary.isOpaque=false
    ordinary.backgroundColor = .clear
    ordinary.orderFrontRegardless()
    panel.orderFrontRegardless()
    for desired in [PetLayer.desktop,.front,.desktop] {
        let menu=NSMenu()
        view.populate(menu)
        view.selectAction(menu.item(withTitle:L("Настройки"))!.submenu!.item(withTag:40+desired.rawValue)!)
        RunLoop.current.run(until:Date().addingTimeInterval(0.09))
        precondition(panel.isVisible && panel.level==desired.level)
        precondition(PetLayer.read(UserDefaults(suiteName:suite)!)==desired)
        let windows=CGWindowListCopyWindowInfo(.optionOnScreenOnly,kCGNullWindowID) as! [[String:Any]]
        let order=windows.compactMap{$0[kCGWindowNumber as String] as? Int}
        guard let cat=order.firstIndex(of:panel.windowNumber),let other=order.firstIndex(of:ordinary.windowNumber) else{exit(1)}
        precondition((cat<other)==(desired == .front))
        print(desired.title,panel.level.rawValue,"OK")
    }
    view.layerDefaults.removePersistentDomain(forName:suite)
    exit(0)
}
if CommandLine.arguments.contains("--window-test"){
    panel.display()
    view.start(.sit)
    for _ in 0..<21 {view.tick()}
    view.request(.sleep)
    for _ in 0..<151 {view.tick()}
    precondition(view.action == .sleep && !view.exiting)
    panel.display()
    view.request(.stretch)
    for _ in 0..<87 {view.tick()}
    precondition(view.action == .idle)
    precondition(view.mask.data!.load(fromByteOffset:64*128+64,as:UInt8.self)>0)
    precondition(view.mask.data!.load(as:UInt8.self)==0)
    print("Window, transitions and alpha OK")
    exit(0)
}
let lab=VisionLab()
lab.onVisit={screen,map,i in view.interact(with:i,in:map,on:screen)}
lab.onDesktop={screen,map in
    view.analysisID=UUID();view.loadingFrame=nil
    view.attach(map,screen:screen)
}
lab.onPlace={screen,map,spot,x,sleeping in view.place(on:screen,world:map,spot:spot,at:x,sleeping:sleeping)}
if CommandLine.arguments.contains("--idle-test"){checkBehavior(view,lab);exit(0)}
if CommandLine.arguments.contains("--travel-demo"){try showTravel(view,panel);exit(0)}
if CommandLine.arguments.contains("--ledge-test"){checkLedges(view,panel);exit(0)}
if CommandLine.arguments.contains("--interaction-test"){checkInteractions(view,lab);exit(0)}
if CommandLine.arguments.contains("--motion-test"){
    PetStyle.mint=true
    view.autonomous=false
    // Exercise the actual press timer, pin, wiggle and release state machine.
    let mouse=NSEvent.mouseLocation
    if let sc=NSScreen.screens.first(where:{$0.frame.contains(mouse)}) {
        panel.setFrameOrigin(CGPoint(x:mouse.x-110,y:mouse.y-120))
        view.loadingFrame=sc.frame
        view.deskURL=NSWorkspace.shared.desktopImageURL(for:sc)
    }
    view.down=mouse
    view.origin=panel.frame.origin
    view.downAt=ProcessInfo.processInfo.systemUptime-0.4
    view.tick()
    precondition(view.dragged && view.carryMove == .lift)
    for _ in 0..<11 {view.tick()}
    precondition(view.carryMove == .held)
    for _ in 0..<80 {view.tick()}
    precondition(view.carryMove == .squirm)
    for _ in 0..<32 {view.tick()}
    precondition(view.carryMove == .held)
    view.dragged=false;view.down=nil;view.loadingFrame=nil
    panel.setFrameOrigin(CGPoint(x:area.midX-110,y:area.midY))
    view.beginFall()
    precondition(view.airborneFrame.hasPrefix("Fall"))
    for _ in 0..<28 {
        view.lastStep-=0.04
        view.tick()
        if view.falling==nil {break}
    }
    precondition(view.action == .land && !view.airborne)
    for _ in 0..<16 {view.tick()}
    precondition(view.action == .idle)
    print("Lift, held, squirm, release, fall and recovery OK")
    let p=CGPoint(x:area.midX-105,y:area.midY)
    let curve=WalkShape(points:[p,CGPoint(x:p.x+65,y:p.y+50),CGPoint(x:p.x+176,y:p.y-45)],area:false)
    for gait in [Action.run,.walk,.sneak] {
        view.perch=Walker(shape:curve,at:p)
        view.start(gait)
        for _ in 0..<170 {
            view.tick()
            precondition(curve.closest(view.perch!.point).point.distance(view.perch!.point)<0.1)
        }
        if gait == .run {precondition(view.perch!.point.distance(curve.points.last!)<0.1)}
        print(gait.rawValue,"distance",view.perch!.offset)
    }
    exit(0)
}
if CommandLine.arguments.contains("--desktop-test"){
    lab.monitor=NSScreen.main
    if CommandLine.arguments.contains("--refresh"),let screen=NSScreen.main,let source=NSWorkspace.shared.desktopImageURL(for:screen){
        lab.load(source,screen:screen,refresh:true)
    } else {lab.loadDesktop()}
    let stop=Date().addingTimeInterval(30)
    while lab.loading && Date()<stop {RunLoop.current.run(until:Date().addingTimeInterval(0.05))}
    if lab.canvas.map==nil{print("Unavailable",lab.hint.stringValue);exit(1)}
    if CommandLine.arguments.contains("--objects-test"){
        let world=lab.canvas.map!
        let screen=NSScreen.main!
        PetStyle.mint=true
        view.autonomous=false
        for kind in [73,77,64]{
            let options=world.objects.indices.filter{world.objects[$0].kind==kind}
            guard let hit=options.first(where:{view.interact(with:$0,in:world,on:screen)}) else{
                print("No suitable placement for",kind);exit(1)
            }
            let desired=world.objects[hit].move!
            checkTrip(view)
            for _ in 0..<1600 {
                if view.action==desired {break}
                view.tick()
            }
            precondition(view.action==desired)
            print(kind,world.objects[hit].confidence,view.action.rawValue,"triggered")
            view.start(.idle)
        }
    }
    if CommandLine.arguments.contains("--table-test"){
        var world=lab.canvas.map!
        world.spots.removeAll{$0.index<0}
        guard let table=world.spots.first(where:{world.objects[$0.index].kind==67}) else {print("Table absent");exit(1)}
        let screen=NSScreen.main!
        view.attach(world,screen:screen)
        let desk=view.desk!
        let dest=desk.project(table.anchor)
        let start=CGPoint(x:dest.x,y:dest.y+screen.frame.height*0.34)
        guard let hit=desk.catchBelow(start,floor:screen.visibleFrame.minY) else {exit(1)}
        precondition(hit.point.y>=dest.y && hit.shape != nil && abs(start.x-hit.point.x)<0.01)
        panel.setFrameOrigin(CGPoint(x:start.x-view.pawX,y:start.y-0.11*d))
        PetStyle.mint=true
        view.dragged=true;view.tick()
        view.dragged=false;view.beginFall()
        var previous=panel.frame.minY
        for _ in 0..<40 {
            view.lastStep-=0.04
            view.tick()
            precondition(panel.frame.minY<=previous+1)
            previous=panel.frame.minY
        }
        precondition(view.falling==nil && view.perch != nil)
        precondition(abs(panel.frame.minY+0.11*d-hit.point.y)<1.5)
        precondition(abs(hit.scale-view.visualScale)<0.01)
        print("Desktop table drop OK. Scale",hit.scale,"bands",world.bands.count)
    }
    print("Desktop placement",lab.canvas.current?.name(in:lab.canvas.map!) ?? "missing", lab.canvas.current?.shape(size:lab.canvas.map!.size).length ?? 0)
    print("Desktop analysis OK",lab.stats.stringValue,"chairs",lab.canvas.map!.objects.filter{$0.kind==62}.map{$0.reason ?? "allowed"},"spots",lab.canvas.map!.spots.count)
    exit(0)
}
if CommandLine.arguments.contains("--vision-test"){
    lab.load(Analyzer.resources.appendingPathComponent("sample.jpg"),screen:nil,
             refresh:CommandLine.arguments.contains("--refresh"))
    let stop=Date().addingTimeInterval(30)
    while lab.loading && Date()<stop {RunLoop.current.run(until:Date().addingTimeInterval(0.05))}
    guard let map=lab.canvas.map,let spot=lab.canvas.current else{print(lab.hint.stringValue);exit(1)}
    precondition(map.spots.count>=2)
    PetStyle.perspective=true
    let far=map.scale(at:CGPoint(x:map.width/2,y:map.height*0.2))
    let near=map.scale(at:CGPoint(x:map.width/2,y:map.height*0.90))
    precondition(near>far && far>=0.48 && near<=1)
    let testDesk=Desk(map:map,frame:NSScreen.main!.frame)
    precondition(testDesk.catchBelow(CGPoint(x:testDesk.frame.maxX+100,y:testDesk.frame.maxY),floor:0)==nil)
    print("Near and far scale",near,far)
    let content=lab.base
    content.layoutSubtreeIfNeeded()
    if let rep=content.bitmapImageRepForCachingDisplay(in:content.bounds) {
        content.cacheDisplay(in:content.bounds,to:rep)
        try! rep.representation(using:.png,properties:[:])!.write(to:URL(fileURLWithPath:"Build/Lab.png"))
    }
    func gesture(_ a:NSPoint,_ b:NSPoint){
        for (type,p) in [(NSEvent.EventType.leftMouseDown,a),(.leftMouseUp,b)] {
            let evt=NSEvent.mouseEvent(with:type,location:lab.canvas.convert(p,to:nil),modifierFlags:[],timestamp:0,
                windowNumber:lab.window.windowNumber,context:nil,eventNumber:1,clickCount:1,pressure:1)!
            if type == .leftMouseDown {lab.canvas.mouseDown(with:evt)} else {lab.canvas.mouseUp(with:evt)}
        }
    }
    let badge=lab.canvas.badge(1).0
    let label=NSPoint(x:badge.midX,y:badge.midY)
    gesture(label,label)
    precondition(lab.whereTo.indexOfSelectedItem==1)
    lab.canvas.showDepth=true
    precondition(lab.canvas.heat != nil)
    let box=lab.canvas.drawingRect
    let a=NSPoint(x:box.midX,y:box.midY)
    let b=NSPoint(x:a.x+150,y:a.y)
    lab.toggleManual()
    gesture(a,a)
    precondition(lab.canvas.current?.index == -1 && !lab.canvas.manual)
    lab.canvas.map!.spots=[]
    lab.updateSelection()
    gesture(a,a)
    precondition(lab.canvas.current?.index == -1)
    gesture(a,b)
    precondition(lab.canvas.current?.index == -1 && lab.canvas.map!.spots.count==1)
    precondition(lab.canvas.current!.right-lab.canvas.current!.left>map.size)
    print("Place labels, single-click and drawn path OK")
    view.place(on:NSScreen.main!,world:map,spot:spot,at:spot.anchor,sleeping:false)
    precondition(view.journey != nil)
    for _ in 0..<3000 {if view.journey == nil {break};view.tick()}
    precondition(view.journey == nil && view.action == .sit)
    precondition(abs(panel.frame.minY+0.11*panel.frame.height-view.baseline!)<1.5)
    view.start(.walk)
    for _ in 0..<111 {view.tick()}
    let cx=panel.frame.minX+panel.frame.width*(view.mirror ? 0.58:0.42)
    precondition(abs(cx-view.perch!.point.x)<1.5)
    func trace(_ pts:[NSPoint]){
        for i in pts.indices {
            let type:NSEvent.EventType=i==0 ? .leftMouseDown : i==pts.count-1 ? .leftMouseUp : .leftMouseDragged
            let evt=NSEvent.mouseEvent(with:type,location:lab.canvas.convert(pts[i],to:nil),modifierFlags:[],timestamp:0,
                windowNumber:lab.window.windowNumber,context:nil,eventNumber:1,clickCount:1,pressure:1)!
            switch type {
            case .leftMouseDown:lab.canvas.mouseDown(with:evt)
            case .leftMouseUp:lab.canvas.mouseUp(with:evt)
            default:lab.canvas.mouseDragged(with:evt)
            }
        }
    }
    let screen=NSScreen.main!
    let up=CGPoint(x:a.x,y:a.y-105)
    gesture(a,up)
    let vertical=lab.canvas.current!
    precondition(vertical.route!.length>100 && !vertical.route!.area)
    view.place(on:screen,world:map,spot:vertical,at:vertical.anchor,sleeping:false)
    for _ in 0..<3000 {if view.journey == nil {break};view.tick()}
    let before=view.perch!.point
    view.start(.walk)
    for _ in 0..<85 {view.tick()}
    precondition(abs(view.perch!.point.x-before.x)<0.1 && abs(view.perch!.point.y-before.y)>10)
    let left=CGPoint(x:a.x-200,y:a.y+84)
    let right=CGPoint(x:a.x+220,y:a.y+100)
    trace([left,a,up,b,right])
    let curve=lab.canvas.current!.route!
    precondition(curve.points.count==5 && !curve.area)
    var pathWalker=Walker(shape:curve,at:curve.points[0])
    pathWalker.begin()
    while pathWalker.step(3) {precondition(curve.closest(pathWalker.point).point.distance(pathWalker.point)<0.01)}
    precondition(pathWalker.point.distance(curve.points.last!)<0.01)
    lab.canvas.showDepth=false
    let boundary=[left,CGPoint(x:left.x+60,y:up.y),up,a,b,CGPoint(x:b.x,y:up.y),CGPoint(x:right.x,y:up.y),right]
    lab.toggleArea()
    trace(boundary)
    let areaSpot=lab.canvas.current!
    let zone=areaSpot.route!
    precondition(zone.area && zone.path.contains(areaSpot.anchor))
    var randomWalk=Walker(shape:zone,at:areaSpot.anchor)
    var travelled:CGFloat=0
    for _ in 0..<40 {
        randomWalk.begin()
        for _ in 0..<60 {
            let old=randomWalk.point
            let moved=randomWalk.step(6)
            travelled+=old.distance(randomWalk.point)
            precondition(zone.path.contains(randomWalk.point))
            if !moved {break}
        }
    }
    precondition(travelled>1000)
    trace(boundary+[left])
    precondition(lab.canvas.current!.route!.area)
    if let rep=content.bitmapImageRepForCachingDisplay(in:content.bounds) {
        content.cacheDisplay(in:content.bounds,to:rep)
        try! rep.representation(using:.png,properties:[:])!.write(to:URL(fileURLWithPath:"Build/Zone.png"))
    }
    print("Vertical, multi-bend and concave zone walks OK")
    print(map.scene,map.spots.count,"placements",lab.stats.stringValue)
    exit(0)
}
if CommandLine.arguments.contains("--clock-test"){
    // Real delivery by AppKit. No changes to persisted pet or layer selection.
    PetStyle.mint=true
    view.useLayer(.front,save:false)
    view.autonomous=false
    view.mirror=false
    view.start(.walk)
    let x=panel.frame.minX
    DispatchQueue.main.asyncAfter(deadline:.now()+1.65){
        let delta=x-panel.frame.minX
        print("Screen clock walk displacement",delta)
        guard delta>40 && delta<124 else {exit(1)}
        view.request(.idle)
        DispatchQueue.main.asyncAfter(deadline:.now()+0.85){
            print("Stopped on",view.action.rawValue)
            exit(view.action == .idle ? 0 : 1)
        }
    }
}
let petMenu=PetMenuBar(cat:view)
panel.orderFrontRegardless()
if CommandLine.arguments.contains("--vision"){lab.open(on:panel.screen,size:d,wallpaper:false)}
if #available(macOS 14.0, *) {
    let clock=FrameClock(view:view)
    let link=view.displayLink(target:clock,selector:#selector(FrameClock.frame(_:)))
    link.preferredFrameRateRange=CAFrameRateRange(minimum:60,maximum:60,preferred:60)
    link.add(to:.main,forMode:.default)
    withExtendedLifetime(link){app.run()}
} else {
    var budget:Double=0
    let timer=Timer.scheduledTimer(withTimeInterval:1/60,repeats:true){_ in
        budget+=(view.fluid || view.activeJourney) ? 60 : 25
        if budget>=60 {budget-=60;view.tick()}
    }
    withExtendedLifetime(timer){app.run()}
}
