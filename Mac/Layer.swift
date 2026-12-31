import Cocoa

enum PetLayer:Int, CaseIterable {
    case front=0
    case desktop=1
    static let key="petWindowLayer"
    static func read(_ prefs:UserDefaults = .standard)->Self {
        PetLayer(rawValue:prefs.integer(forKey:key)) ?? .front
    }
    var title:String {self == .front ? L("Поверх окон") : L("На рабочем столе")}
    var level:NSWindow.Level {
        switch self {
        case .front:return .floating
        case .desktop:
            // Above Finder's desktop icons but below normal application windows.
            return NSWindow.Level(rawValue:Int(CGWindowLevelForKey(.desktopIconWindow))+1)
        }
    }
}

extension KittenView {
    func useLayer(_ layer:PetLayer,save:Bool=true) {
        guard let win=window else{return}
        if save {layerDefaults.set(layer.rawValue,forKey:PetLayer.key)}
        win.level=layer.level
        if layer == .desktop {leaveWindow()}
        win.collectionBehavior=layer == .desktop ?
            [.canJoinAllSpaces,.stationary,.ignoresCycle] : [.canJoinAllSpaces,.ignoresCycle]
        if win.isVisible {win.orderFrontRegardless()}
        if indicator.isVisible {
            indicator.level=win.level
            indicator.order(.below,relativeTo:win.windowNumber)
        }
    }
}

// The menu bar stays accessible even with the cat fully covered.
final class PetMenuBar:NSObject,NSMenuDelegate {
    private let item=NSStatusBar.system.statusItem(withLength:NSStatusItem.squareLength)
    private let cat:KittenView
    init(cat:KittenView) {
        self.cat=cat
        super.init()
        if let image=NSImage(systemSymbolName:"pawprint.fill",accessibilityDescription:"Pepepet") {
            image.isTemplate=true
            item.button?.image=image
        } else {item.button?.title="🐾"}
        item.button?.toolTip="Pepepet"
        let menu=NSMenu()
        menu.delegate=self
        item.menu=menu
    }
    func menuNeedsUpdate(_ menu:NSMenu) {
        menu.removeAllItems()
        cat.populate(menu)
    }
}
