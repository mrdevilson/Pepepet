import Cocoa

extension CGPoint {
    func distance(_ b:CGPoint)->CGFloat {hypot(b.x-x,b.y-y)}
    func toward(_ b:CGPoint,_ t:CGFloat)->CGPoint {CGPoint(x:x+(b.x-x)*t,y:y+(b.y-y)*t)}
}

// Coordinates describe the center of the paws. The map uses a top-left origin;
// the desktop uses a bottom-left origin. Convert once on placement.
struct WalkShape:Codable {
    var points:[CGPoint]
    var area:Bool
    var path:NSBezierPath {
        let p=NSBezierPath()
        p.windingRule = .evenOdd
        p.move(to:points[0])
        for q in points.dropFirst(){p.line(to:q)}
        if area {p.close()}
        return p
    }
    var length:CGFloat {zip(points,points.dropFirst()).reduce(0){$0+$1.0.distance($1.1)}}
    func at(_ distance:CGFloat)->CGPoint {
        var remaining=max(0,distance)
        for (a,b) in zip(points,points.dropFirst()){
            let d=a.distance(b)
            if d>0 && d>=remaining {return a.toward(b,remaining/d)}
            remaining-=d
        }
        return points.last!
    }
    func closest(_ point:CGPoint)->(point:CGPoint,offset:CGFloat) {
        var best=points[0],offset:CGFloat=0,base:CGFloat=0
        for (a,b) in zip(points,points.dropFirst()){
            let d=a.distance(b)
            if d==0 {continue}
            let dot=(point.x-a.x)*(b.x-a.x)+(point.y-a.y)*(b.y-a.y)
            let t=min(1,max(0,dot/(d*d)))
            let q=a.toward(b,t)
            if q.distance(point)<best.distance(point){best=q;offset=base+d*t}
            base+=d
        }
        return (best,offset)
    }
    // Find an interior landing even for a crescent whose centroid lies outside.
    func interior()->CGPoint? {
        let polygon=path,box=polygon.bounds
        guard box.width>0,box.height>0 else{return nil}
        var best:CGPoint?,radius:CGFloat=0
        let outline=WalkShape(points:points+[points[0]],area:false)
        for i in 1..<20 {
            for j in 1..<20 {
                let p=CGPoint(x:box.minX+box.width*CGFloat(i)/20,y:box.minY+box.height*CGFloat(j)/20)
                guard polygon.contains(p) else{continue}
                let clearance=outline.closest(p).point.distance(p)
                if clearance>radius {radius=clearance;best=p}
            }
        }
        return best
    }
    func visible(from a:CGPoint,to b:CGPoint)->Bool {
        // Reject every crossing of the boundary, including thin notches in concave areas.
        func side(_ p:CGPoint,_ q:CGPoint,_ r:CGPoint)->CGFloat {
            (q.x-p.x)*(r.y-p.y)-(q.y-p.y)*(r.x-p.x)
        }
        for j in points.indices {
            let p=points[j],q=points[(j+1)%points.count]
            if side(a,b,p)*side(a,b,q)<=0 && side(p,q,a)*side(p,q,b)<=0 {return false}
        }
        return true
    }
}

struct Walker {
    let shape:WalkShape
    var point:CGPoint
    var offset:CGFloat
    var direction:CGFloat=0
    var target:CGPoint?
    init(shape:WalkShape,at point:CGPoint){
        self.shape=shape;self.point=point
        offset=shape.closest(point).offset
    }
    var mobile:Bool {shape.points.count>1 && shape.length>1}
    mutating func begin(){
        if !shape.area {
            if direction==0 {direction=offset<shape.length/2 ? 1 : -1}
            if offset<=0 {direction=1}
            if offset>=shape.length {direction = -1}
            return
        }
        let path=shape.path,box=path.bounds
        target=nil
        // Prefer a long straight leg fully contained inside the selected area.
        for _ in 0..<48 {
            let p=CGPoint(x:.random(in:box.minX...box.maxX),y:.random(in:box.minY...box.maxY))
            if point.distance(p)>point.distance(target ?? point) && path.contains(p) && shape.visible(from:point,to:p){
                target=p
            }
        }
    }
    mutating func step(_ distance:CGFloat)->Bool {
        if shape.area {
            guard let goal=target else{return false}
            let d=point.distance(goal)
            if d<=distance {point=goal;return false}
            point=point.toward(goal,distance/d)
            return true
        }
        let length=shape.length
        offset=min(length,max(0,offset+direction*distance))
        point=shape.at(offset)
        return offset>0 && offset<length
    }
}

extension Perch {
    var anchor:CGPoint {CGPoint(x:landing,y:y)}
    func name(in world:World)->String {
        if index == -2 {return L("Край экрана")}
        if index>=0 {return L(world.objects[index].label)}
        if let route=route {return route.area ? L("Моя зона"):L("Мой путь")}
        return L("Моя точка")
    }
    func shape(size:CGFloat)->WalkShape {
        if let route=route {return route}
        let a=left+size*0.21,b=right-size*0.21
        if b-a<1 {return WalkShape(points:[anchor],area:false)}
        return WalkShape(points:[CGPoint(x:a,y:y),CGPoint(x:b,y:y)],area:false)
    }
}

extension World {
    // This is a screen-space fallback, never a claim that the model found furniture.
    mutating func addScreenEdge(_ screen:NSScreen?){
        guard spots.isEmpty else{return}
        let frame=screen?.frame ?? CGRect(x:0,y:0,width:width,height:height)
        let visible=screen?.visibleFrame ?? frame
        let bottom=height-(visible.minY-frame.minY)*height/frame.height-size*0.04
        let left=(visible.minX-frame.minX)*width/frame.width+size*0.36
        let right=(visible.maxX-frame.minX)*width/frame.width-size*0.36
        guard right>left, bottom>size*0.8 else{return}
        var best:ClosedRange<CGFloat>?
        var longest:CGFloat = -1
        let boxes=objects.flatMap{$0.paths}.compactMap{polygon->CGRect? in
            var box=CGRect.null
            for p in polygon where p.count>=2 {box=box.union(CGRect(x:p[0],y:p[1],width:1,height:1))}
            return box.isNull ? nil : box
        }
        // In a busy scene keep the cat along the screen edge, away from the largest overlaps.
        let count=max(1,Int((right-left)/4))
        var scores=[CGFloat]()
        for i in 0...count {
            let x=left+(right-left)*CGFloat(i)/CGFloat(count)
            let cat=CGRect(x:x-size*0.36,y:bottom-size*0.76,width:size*0.72,height:size*0.76)
            scores.append(boxes.reduce(CGFloat(0)){acc,box in
                let overlap=box.intersection(cat)
                return acc+(overlap.isNull ? 0 : overlap.width*overlap.height)
            })
        }
        let limit=(scores.min() ?? 0)+size*size*0.01
        var start=0
        for i in 0...scores.count {
            if i<scores.count && scores[i]<=limit {continue}
            if i>start {
                let a=left+(right-left)*CGFloat(start)/CGFloat(count)
                let b=left+(right-left)*CGFloat(i-1)/CGFloat(count)
                if b-a>longest {longest=b-a;best=a...b}
            }
            start=i+1
        }
        if let range=best {
            let landing=(range.lowerBound+range.upperBound)/2
            // The desktop edge supports the entire cat. Avoid clutter at landing,
            // but don't trap the walker in a gap only a few pixels wide.
            let span=min(right-left,max(size*1.6,range.upperBound-range.lowerBound))
            let start=max(left,min(landing-span/2,right-span))
            spots.append(Perch(index:-2,left:start-size*0.21,right:start+span+size*0.21,
                               y:bottom,landing:landing))
        }
    }
}
