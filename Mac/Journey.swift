import Cocoa

/// One animation sample and its *world-space* paw position, never a panel origin.
/// Keeping that distinction allows a change of facing or size in mid-trip.
struct TravelFrame {
    let name:String
    let at:CGPoint
    let right:Bool
    let pivot:CGFloat
    let supported:Bool
}

struct Journey {
    var frames=[TravelFrame]()
    var cursor=0
    var point:CGPoint
    var right:Bool
    let size:CGFloat
    let fromScale:CGFloat
    let toScale:CGFloat
    let pose:Action
    var route:WalkShape?
    var edge:Ledge?
    var correction=CGPoint.zero
    var current:TravelFrame {frames[min(cursor,frames.count-1)]}

    static func ease(_ t:CGFloat)->CGFloat {
        let u=min(1,max(0,t))
        return u*u*(3-2*u)
    }
    mutating func add(_ frame:String,_ location:CGPoint,_ grounded:Bool=true,_ pivot:CGFloat?=nil){
        frames.append(TravelFrame(name:frame,at:location,right:right,pivot:pivot ?? (right ? 0.58:0.42),supported:grounded))
        point=location
    }
    mutating func face(_ new:Bool) {
        guard new != right else{return}
        for f in 0...24 {
            let step=min(f,24-f)
            if f==12 {right=new}
            let offset:CGFloat=right ? 0.08 : -0.08
            add(String(format:"Pivot%03d",step),point,true,0.5+offset*(1-Self.ease(CGFloat(step)/12)))
        }
    }
    /// Walk the full distance including the acceleration and braking portions.
    /// Select whole or eighth cycles, so there is no last-frame snap to the goal.
    mutating func walk(_ goal:CGPoint) {
        let length=point.distance(goal)
        if length<0.6 {return}
        if abs(goal.x-point.x)>size*0.08 {face(goal.x>point.x)}
        let origin=point
        let fast=PetStyle.mint && length>size*1.85
        let gait:Action=fast ? .run:.walk
        let pace=size*gait.speed*max(0.55,(fromScale+toScale)*0.5)
        let n=gait.intro
        let end=PetStyle.mint ? gait.outro : 10
        let slot=PetStyle.mint ? gait.length/8 : gait.length
        let desired=length/pace-CGFloat(n+end)/2
        let steps=max(0,Int((desired/CGFloat(slot)).rounded()))*slot
        let full=CGFloat(steps)+CGFloat(n+end)*0.5
        let source=n+steps+end
        let duration=PetStyle.mint ? source : Int((Double(source)*60/25).rounded())
        func integral(_ t:CGFloat)->CGFloat {t*t*t*(1-0.5*t)}
        for f in 0..<duration {
            let t=CGFloat(f)*CGFloat(source)/CGFloat(duration)
            let idx=Int(t)
            let frame:String
            let traveled:CGFloat
            if idx<n {
                frame=gait.frame(idx-n)
                traveled=CGFloat(n)*integral(t/CGFloat(n))
            } else if idx<n+steps {
                frame=gait.frame((idx-n)%gait.length)
                traveled=t-CGFloat(n)/2
            } else {
                let k=idx-n-steps
                frame=PetStyle.mint ? gait.rawValue+"Stop\((steps%gait.length)/slot)_"+String(format:"%03d",k) : gait.frame(-1-k)
                traveled=full-CGFloat(end)*integral((CGFloat(source)-t)/CGFloat(end))
            }
            add(frame,origin.toward(goal,traveled/full))
        }
        add("Idle000",goal)
    }

    /// A real takeoff, a curved flight and a landing on a different support.
    mutating func leap(_ goal:CGPoint) {
        let origin=point
        if abs(goal.x-point.x)>size*0.08 {face(goal.x>point.x)}
        let flight=max(32,Int(origin.distance(goal)/size*27))
        let extra=min(size*0.56,origin.distance(goal)*0.17)
        for f in 0..<(flight+30){
            let t=CGFloat(f-12)/CGFloat(flight)
            let u=min(1,max(0,t))
            let pose=t<0 ? f/2 : t>1 ? 22+(f-12-flight)/2 : 6+Int(16*u)
            var p=origin.toward(goal,Self.ease(u))
            p.y+=extra*4*u*(1-u)
            add(Action.jump.frame(min(29,pose)),p,t<=0 || t>=1)
        }
    }

    /// The paws alternate grips while the body rises. The final pull brings
    /// the belly over the rim before the cat rests its weight on all four feet.
    mutating func climb(to goal:CGPoint,facing:Bool) {
        face(facing)
        let start=point
        let height=goal.y-start.y
        let pull=min(size*0.39,height*0.78)
        let cycles=max(0,Int(((height-pull)/(size*0.26)).rounded()))
        let climbHeight=height-pull
        let takeoff=min(climbHeight,cycles==0 ? climbHeight : size*0.055)
        let gripX=start.x+(goal.x-start.x)*0.06
        for f in 0..<24 {
            let u=Self.ease(CGFloat(f)/24)
            add(Action.reach.frame(f),CGPoint(x:start.x+(gripX-start.x)*u,y:start.y+takeoff*u),false)
        }
        let count=32*cycles
        for f in 0..<count {
            let u=CGFloat(f)/CGFloat(count)
            let weight=sin(4*CGFloat.pi*CGFloat(f)/32)
            add(Action.climb.frame(f%32),CGPoint(x:gripX,y:start.y+takeoff+(climbHeight-takeoff)*u-size*0.003*weight),false)
        }
        for f in 0..<30 {
            let t=CGFloat(f)/29
            let x=gripX+(goal.x-gripX)*Self.ease((t-0.14)/0.86)
            let y=goal.y-pull*(1-Self.ease(t/0.86))+size*0.023*sin(CGFloat.pi*t)
            add(Action.mount.frame(f),CGPoint(x:x,y:y),t>0.79)
        }
    }
}

extension KittenView {
    var contactRatio:CGFloat {
        guard !airborne && action == .sleep else{return 0.11}
        return 0.11-0.03*min(1,max(0,CGFloat(frameNumber+10)/10))
    }
    func travel(to goal:CGPoint,along route:WalkShape?,edge:Ledge?=nil,
                pose:Action,faceRight:Bool?=nil,scale:CGFloat=1){
        guard let win=window else{return}
        let from=footPosition()
        let d=bounds.width
        var plan=Journey(point:from,right:mirror,size:d,fromScale:visualScale,
                         toScale:scale,pose:pose,route:route,edge:edge)
        if action.transition && !action.moving && journey==nil {
            let start=min(-1,frameNumber)
            for k in stride(from:start,through:-10,by:-1) {
                for _ in 0..<2 {plan.add(action.frame(k),from)}
            }
        }
        let climb=edge != nil && goal.y-from.y>d*0.11
        let direction=climb ? (faceRight ?? (goal.x>=from.x)) : (goal.x>=from.x)
        let gap=abs(goal.x-from.x)
        var approach=goal.x
        if climb {
            // Approach the jamb from outside, then pull across the top corner.
            let reach=d*(PetStyle.mint ? 0.626 : 0.57)
            approach-=direction ? reach : -reach
            if let area=win.screen?.visibleFrame {approach=max(area.minX+0.42*d,min(approach,area.maxX-0.42*d))}
        }
        var staging=CGPoint(x:approach,y:from.y)
        // Respect the bounds of the starting ledge instead of strolling through air.
        if let old=ledges.attached {
            staging.x=old.clamp(approach)
        } else if let origin=perch, !origin.shape.area, origin.shape.points.count==2,
                  let a=origin.shape.points.first,let b=origin.shape.points.last,abs(a.y-b.y)<5 {
            staging.x=min(max(a.x,b.x),max(min(a.x,b.x),approach))
        }
        if abs(goal.y-from.y)<d*0.08 && abs(approach-staging.x)<2 {
            plan.walk(goal)
        } else if climb {
            if abs(staging.x-from.x)>d*0.10 {plan.walk(staging)}
            if abs(plan.point.x-approach)>d*0.16 {
                plan.leap(CGPoint(x:approach,y:from.y))
            }
            plan.climb(to:goal,facing:direction)
        } else {
            if gap>d*0.7 && abs(staging.x-from.x)>d*0.2 {
                let dx=staging.x-from.x
                let walkTo=from.x+(dx>0 ? 1.0 : -1.0)*min(abs(dx),max(0,gap-d*0.43))
                plan.walk(CGPoint(x:walkTo,y:from.y))
            }
            plan.leap(goal)
        }
        if let faceRight=faceRight {plan.face(faceRight)}
        plan.add("Idle000",goal)
        releasePerch()
        start(.idle)
        journey=plan
    }
    func advanceJourney()->Bool {
        guard var plan=journey,let win=window else{return false}
        let frame=plan.current
        var pos=frame.at
        if let old=plan.edge {
            guard let match=availableEdges().filter({old.same($0)}).min(by:{
                abs($0.clamp(plan.point.x)-plan.point.x)<abs($1.clamp(plan.point.x)-plan.point.x)
            }) else {
                releasePerch();beginFall(excluding:old.box.id);return true
            }
            let x=match.clamp(plan.point.x+match.box.rect.minX-old.box.rect.minX)
            let desired=CGPoint(x:x-plan.point.x,y:match.y-plan.point.y)
            // A moved window must not pull the cat instantly across the desktop.
            let dist=plan.correction.distance(desired)
            if dist>0.01 {plan.correction=plan.correction.toward(desired,min(1,12/dist))}
            pos.x+=plan.correction.x;pos.y+=plan.correction.y
            let progress=CGFloat(plan.cursor)/CGFloat(plan.frames.count)
            if progress<0.75 && dist>bounds.width*1.8 {releasePerch();beginFall();return true}
        }
        let t=Journey.ease(CGFloat(plan.cursor+1)/CGFloat(plan.frames.count))
        targetScale=plan.toScale
        visualScale=plan.fromScale+(plan.toScale-plan.fromScale)*t
        mirror=frame.right
        win.setFrameOrigin(CGPoint(x:pos.x-bounds.width*frame.pivot,y:pos.y-bounds.width*0.11))
        renderFrame()
        plan.cursor+=1
        if plan.cursor<plan.frames.count {journey=plan;return true}
        journey=nil
        if let old=plan.edge {
            guard let edge=availableEdges().first(where:{$0.same(old) && abs($0.clamp(pos.x)-pos.x)<1 && abs($0.y-pos.y)<1}) else{
                beginFall();return true
            }
            ledges.attached=edge;plan.route=edge.path
        }
        perch=plan.route.map{Walker(shape:$0,at:pos)}
        baseline=pos.y
        start(plan.pose)
        return true
    }
}

extension KittenView {
    /// A resize is about the world contact, independent of the transparent panel bounds.
    func resizePet(to d:CGFloat) {
        guard let win=window, d != bounds.width else{return}
        let old=win.frame
        let ratio=contactRatio
        let horizontal=mirror ? CGFloat(0.58) : 0.42
        var contact=perch?.point ?? footPosition()
        if let trip=journey {contact=CGPoint(x:trip.current.at.x+trip.correction.x,y:trip.current.at.y+trip.correction.y)}
        if let y=baseline {contact.y=y}
        if let edge=ledges.attached {contact.y=edge.box.rect.maxY-Ledge.inset}
        let screen=win.screen
        let newOrigin=CGPoint(x:contact.x-d*horizontal,y:contact.y-d*ratio)
        win.setFrame(CGRect(origin:newOrigin,size:CGSize(width:d,height:d)),display:true)
        freeX=win.frame.minX
        if ledges.attached != nil {
            ledges.refresh(force:true)
            followWindow()
        } else if journey==nil && !airborne && perch==nil {
            fit()
        }
        if falling != nil {beginFall()}
        if down != nil {origin.x+=newOrigin.x-old.minX;origin.y+=newOrigin.y-old.minY}
        analysisID=UUID()
        loadingFrame=nil
        deskURL=nil
        if desk != nil,let display=screen {prepare(display)}
        renderFrame()
    }
}
