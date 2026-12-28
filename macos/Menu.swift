import AppKit
import Foundation

final class MenuApp: NSObject, NSApplicationDelegate {
    let state = FileManager.default.homeDirectoryForCurrentUser.appendingPathComponent("Library/Application Support/LocalCutout/data")
    let resources = Bundle.main.resourceURL!
    let item = NSStatusBar.system.statusItem(withLength:NSStatusItem.variableLength)
    let menu = NSMenu()
    let status = NSMenuItem()
    let service = Process()
    let zh = Locale.preferredLanguages.first?.hasPrefix("zh") == true
    var opened = false
    var stopping = false
    var polling:Timer?
    var lockFD:Int32 = -1
    func t(_ cn:String,_ en:String)->String { zh ? cn : en }
    func add(_ label:String,_ action:Selector,_ key:String=""){
        let button = menu.addItem(withTitle:label,action:action,keyEquivalent:key)
        button.target = self
    }
    func alert(_ message:String){
        let a=NSAlert()
        a.messageText="LocalCutout 2.0"
        a.informativeText=message
        NSApp.activate(ignoringOtherApps:true)
        a.runModal()
    }
    func applicationDidFinishLaunching(_ note: Notification) {
        umask(0o077)
        do {
            try FileManager.default.createDirectory(at:state,withIntermediateDirectories:true,attributes:[.posixPermissions:0o700])
            lockFD = Darwin.open(state.appendingPathComponent("app.lock").path,O_CREAT|O_RDWR,0o600)
            guard lockFD >= 0, flock(lockFD,LOCK_EX|LOCK_NB)==0 else {
                alert(t("已有实例运行或用户目录不可写。","Already running or unable to write app data."))
                NSApp.terminate(nil)
                return
            }
            let logo=NSImage(contentsOf:resources.appendingPathComponent("brand.png"))
            logo?.size=NSSize(width:18,height:18)
            item.button?.image=logo
            item.button?.toolTip="LocalCutout 2.0"
            if logo==nil { item.button?.title="LC" }
            menu.autoenablesItems=false
            menu.addItem(withTitle:"LocalCutout 2.0",action:nil,keyEquivalent:"").isEnabled=false
            status.title=t("正在启动…","Starting…")
            status.isEnabled=false
            menu.addItem(status)
            menu.addItem(.separator())
            add(t("打开工作台","Open workspace"),#selector(work),"o")
            add(t("安装 Photoshop 插件","Install Photoshop panel"),#selector(install))
            add(t("复制 Photoshop 备用配对码","Copy Photoshop pairing code"),#selector(pair))
            menu.addItem(.separator())
            add(t("重试模型准备","Retry model preparation"),#selector(retry))
            add(t("打开数据和日志目录","Open data and logs"),#selector(logs))
            add(t("退出 LocalCutout","Quit LocalCutout"),#selector(quit),"q")
            item.menu=menu
            for name in ["status.json","stop","ps-pair.txt"] {
                try? FileManager.default.removeItem(at:state.appendingPathComponent(name))
            }
            let dir=resources.appendingPathComponent("service")
            service.executableURL=resources.appendingPathComponent("python/bin/python3.12")
            service.currentDirectoryURL=dir
            service.arguments=["-E","-s","-B","-u","portable_bootstrap.py"]
            var env=ProcessInfo.processInfo.environment.filter { !$0.key.hasPrefix("PYTHON") && !$0.key.hasPrefix("CUTOUT_") }
            env["PYTHONNOUSERSITE"]="1"
            env["PYTHONDONTWRITEBYTECODE"]="1"
            env["OPENBLAS_NUM_THREADS"]="2"
            env["NUMBA_NUM_THREADS"]="2"
            service.environment=env
            let log=state.appendingPathComponent("bootstrap-error.log")
            try Data().write(to:log,options:.atomic)
            let out=try FileHandle(forWritingTo:log)
            service.standardOutput=out
            service.standardError=out
            try service.run()
            polling=Timer.scheduledTimer(withTimeInterval:0.6,repeats:true){[weak self] _ in self?.tick()}
        } catch { alert(error.localizedDescription); NSApp.terminate(nil) }
    }
    func tick(){
        if stopping { return }
        if !service.isRunning {
            polling?.invalidate()
            status.title=t("服务已停止","Service stopped")
            alert(t("启动失败，请查看数据目录中的日志。","The service stopped. See the logs in the data folder."))
            logs()
            NSApp.terminate(nil)
            return
        }
        guard let raw=try? Data(contentsOf:state.appendingPathComponent("status.json")),
              let s=try? JSONSerialization.jsonObject(with:raw) as? [String:Any] else { return }
        switch s["phase"] as? String {
        case "ready":status.title=t("本机引擎就绪 · CPU","Ready · CPU")
        case "error":status.title=t("模型准备失败，可重试","Model unavailable · Retry")
        case "downloading":status.title=t("正在下载模型","Downloading model") + ((s["percent"] as? Double).map{ " · \(Int($0))%" } ?? "")
        default:status.title=t("正在准备…","Preparing…")
        }
        if !opened && s["web_available"] as? Bool == true { opened=true;work() }
    }
    func applicationShouldHandleReopen(_ sender:NSApplication,hasVisibleWindows flag:Bool)->Bool {
        if opened { work() }
        return true
    }
    @objc func work(){
        guard opened && service.isRunning else { return }
        NSWorkspace.shared.open(URL(string:"http://127.0.0.1:8769"+(zh ? "/static/index-zh.html" : "/"))!)
    }
    @objc func install(){
        if !NSWorkspace.shared.open(resources.appendingPathComponent("service/LocalCutout-PS-2.0.ccx")) {
            alert(t("请先安装 Adobe Creative Cloud 桌面应用。","Install Creative Cloud Desktop first."))
        }
    }
    @objc func logs(){NSWorkspace.shared.open(state)}
    @objc func retry(){do{try Data().write(to:state.appendingPathComponent("retry-model"),options:.atomic)}catch{alert(error.localizedDescription)}}
    @objc func pair(){
        let code=UUID().uuidString.replacingOccurrences(of:"-",with:"").lowercased()
        do{
            try code.write(to:state.appendingPathComponent("ps-pair.txt"),atomically:true,encoding:.utf8)
            let p=NSPasteboard.general
            p.clearContents()
            p.setString(code,forType:.string)
            status.title=t("已复制，5 分钟内粘贴到插件","Copied · Paste within 5 min")
        }catch{alert(error.localizedDescription)}
    }
    @objc func quit(){NSApp.terminate(nil)}
    func applicationShouldTerminate(_ sender:NSApplication)->NSApplication.TerminateReply {
        if !service.isRunning {return .terminateNow}
        if stopping {return .terminateLater}
        let a=NSAlert()
        a.messageText=t("退出 LocalCutout？","Quit LocalCutout?")
        a.informativeText=t("正在处理的任务会中断。","Running jobs will be interrupted.")
        a.addButton(withTitle:t("退出","Quit"))
        a.addButton(withTitle:t("取消","Cancel"))
        guard a.runModal() == .alertFirstButtonReturn else{return .terminateCancel}
        stopping=true
        polling?.invalidate()
        service.terminationHandler={_ in DispatchQueue.main.async{NSApp.reply(toApplicationShouldTerminate:true)}}
        do{try Data().write(to:state.appendingPathComponent("stop"),options:.atomic)}catch{service.terminate()}
        DispatchQueue.main.asyncAfter(deadline:.now()+20){[weak self] in
            if let p=self?.service,p.isRunning{p.terminate()}
        }
        return .terminateLater
    }
}
let app=NSApplication.shared
app.setActivationPolicy(.accessory)
let delegate=MenuApp()
app.delegate=delegate
app.run()
