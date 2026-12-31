import Foundation

// The model outputs and saved annotations use stable Russian source strings.
// Translate only for display so changing language never invalidates a map.
enum Language:String,CaseIterable {
    case english="en", russian="ru", spanish="es", chinese="zh-Hans", german="de"
    var name:String {
        switch self {
        case .english:return "English"
        case .russian:return "Русский"
        case .spanish:return "Español"
        case .chinese:return "简体中文"
        case .german:return "Deutsch"
        }
    }
    static var current=Language(rawValue:UserDefaults.standard.string(forKey:"language") ?? "") ?? .english
    static let table:[String:[String]] = {
        let path=Bundle.main.url(forResource:"Strings",withExtension:"txt")!
        let lines=try! String(contentsOf:path,encoding:.utf8)
        var rows=[String:[String]]()
        for line in lines.split(separator:"\n") where !line.hasPrefix("#"){
            let fields=line.components(separatedBy:"|")
            precondition(fields.count==allCases.count && !fields.contains("") && rows[fields[0]]==nil,"Invalid translation: "+String(line))
            rows[fields[0]]=[fields[1],fields[0]]+fields.dropFirst(2)
        }
        return rows
    }()
}
func L(_ key:String)->String {
    guard let line=Language.table[key] else{return key}
    return line[Language.allCases.firstIndex(of:Language.current)!]
}
