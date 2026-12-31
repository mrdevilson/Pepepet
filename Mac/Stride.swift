import Cocoa
import QuartzCore

extension KittenView {
    var fluid:Bool { PetStyle.mint && action.moving && !airborne }
    var spriteName:String {
        if airborne {return airborneFrame}
        if let trip=journey {return trip.current.name}
        if fluid {
            if let f=turnFrame {return String(format:"Pivot%03d",min(f,24-f))}
            if let slot=stopSlot {
                return action.rawValue+"Stop\(slot)_"+String(format:"%03d",frameNumber)
            }
        }
        return (action == .idle ? idlePose : action).frame(frameNumber)
    }
    var groundStep:CGFloat {bounds.width*action.speed*visualScale}
    func spaceAhead(_ win:NSWindow)->CGFloat {
        if let w=perch {
            if w.shape.area {return w.point.distance(w.target ?? w.point)}
            return w.direction<0 ? w.offset : w.shape.length-w.offset
        }
        guard let rect=win.screen?.visibleFrame else{return 0}
        return max(0,mirror ? rect.maxX-freeX-win.frame.width : freeX-rect.minX)
    }

    // Exact integral of the speed used by the joint solver in transitions.py.
    func ramp(_ i:Int,_ n:Int)->CGFloat {
        func primitive(_ x:CGFloat)->CGFloat { x*x*x*(1-0.5*x) }
        let t=CGFloat(n)
        return t*(primitive(CGFloat(i+1)/t)-primitive(CGFloat(i)/t))
    }
    func finishStride(){
        let go=next ?? .idle
        next=nil
        start(go)
    }

    func gaitTick(){
        guard let win=window else{return}
        if let f=turnFrame {
            // Only reflect the sprite when the cat is looking straight at us.
            if f==12 {mirror.toggle()}
            if let p=perch?.point {
                let u=CGFloat(min(f,24-f))/12
                let pivot=pawX+(bounds.midX-pawX)*u*u*(3-2*u)
                win.setFrameOrigin(CGPoint(x:p.x-pivot,y:p.y-0.11*bounds.width))
            }
            renderFrame()
            turnFrame=f==23 ? nil : f+1
            return
        }
        let slotSize=action.length/8
        if frameNumber>=0 && stopSlot==nil && frameNumber%slotSize==0 {
            let limit=spaceAhead(win)
            let braking=groundStep*CGFloat(action.outro)/2
            // Choose the nearest attainable braking phase. Never walk through
            // the end of a short route just to finish a cycle.
            if next != nil || limit<=braking+groundStep*CGFloat(slotSize)*0.5 {
                stopSlot=frameNumber/slotSize
                frameNumber=0
                brakeRatio=min(next==nil ? 1.5 : 1,limit/max(0.01,braking))
            }
        }
        renderFrame()
        let progress:CGFloat
        if frameNumber<0 {
            progress=ramp(action.intro+frameNumber,action.intro)
        } else if stopSlot != nil {
            progress=brakeRatio*ramp(action.outro-1-frameNumber,action.outro)
        } else {progress=1}
        if down==nil {
            let distance=min(groundStep*progress,spaceAhead(win))
            if var walker=perch {
                _=walker.step(distance)
                let p=walker.point
                perch=walker
                baseline=p.y
                win.setFrameOrigin(CGPoint(x:p.x-pawX,y:p.y-bounds.height*0.11))
                // At a switchback settle onto the paws before turning. Ignore
                // very small horizontal changes around nearly vertical tangents.
                if !walker.shape.area && next==nil && stopSlot==nil && frameNumber>=0 {
                    var probe=walker
                    _=probe.step(groundStep*CGFloat(action.outro)*0.6)
                    let ahead=probe.point.x-p.x
                    if abs(ahead)>max(1,bounds.width*0.014) && (ahead>0) != mirror {
                        next=action
                    }
                }
            } else {
                freeX+=mirror ? distance : -distance
                win.setFrameOrigin(CGPoint(x:freeX,y:win.frame.minY))
            }
        }
        frameNumber+=1
        if stopSlot != nil {
            if frameNumber>=action.outro {finishStride()}
        } else if frameNumber>=action.length {
            frameNumber=0
            remaining-=1
            if remaining<=0 && next==nil {next = .idle}
        }
    }
}

// Use the screen clock for 60 Hz movement. A fractional accumulator keeps
// the original 25 Hz clips and the drag physics at their original tempo.
@available(macOS 14.0, *)
final class FrameClock:NSObject {
    let view:KittenView
    var previous=0.0,credit=0.0
    init(view:KittenView){self.view=view}
    @objc func frame(_ link:CADisplayLink){
        let elapsed=previous==0 ? 0 : max(0,link.targetTimestamp-previous)
        previous=link.targetTimestamp
        credit+=min(elapsed,0.05)
        let interval=1.0/Double(view.activeJourney ? 60 : view.fluid ? view.action.fps : 25)
        if credit+0.00001>=interval {
            credit=min(interval,credit-interval)
            view.tick()
        }
    }
}
