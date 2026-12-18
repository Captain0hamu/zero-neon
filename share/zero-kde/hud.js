// Native Plasma 6.8 sensor faces. Never transfer existing applets across panels.
var ps = panels();
var rail = null;
for (var i = 0; i < ps.length; ++i) {
    ps[i].currentConfigGroup = ["ZeroCustomization"];
    if (ps[i].readConfig("Role", "") === "telemetry") rail = ps[i];
}
if (!rail) {
    rail = new Panel;
    rail.currentConfigGroup = ["ZeroCustomization"];
    rail.writeConfig("Role", "telemetry");
}
rail.screen = panelById(27).screen;
rail.location = "right";
rail.height = 200;
rail.alignment = "center";
rail.offset = 0;
rail.lengthMode = "custom";
rail.minimumLength = 700;
rail.maximumLength = 700;
rail.length = 700;
rail.floating = true;
rail.opacity = "translucent";
rail.hiding = "none";

function widget(type) {
    var list = rail.widgets(type);
    return list.length ? list[0] : rail.addWidget(type);
}
function setting(w, group, key, value) {
    w.currentConfigGroup = group;
    w.writeConfig(key, value);
}
function sensors(w, ids, totals) {
    setting(w, [], "CurrentPreset", "org.kde.plasma.systemmonitor");
    setting(w, ["Sensors"], "highPrioritySensorIds", JSON.stringify(ids));
    setting(w, ["Sensors"], "totalSensors", JSON.stringify(totals));
    setting(w, ["Sensors"], "lowPrioritySensorIds", "[]");
}
function pie(w, title, id, color) {
    sensors(w, [id], [id]);
    setting(w, ["Appearance"], "title", title);
    setting(w, ["Appearance"], "showTitle", true);
    setting(w, ["Appearance"], "chartFace", "org.kde.ksysguard.piechart");
    setting(w, ["SensorColors"], id, color);
    setting(w, ["org.kde.ksysguard.piechart", "General"], "rangeAuto", false);
    setting(w, ["org.kde.ksysguard.piechart", "General"], "rangeFrom", 0);
    setting(w, ["org.kde.ksysguard.piechart", "General"], "rangeTo", 100);
    setting(w, ["org.kde.ksysguard.piechart", "General"], "showLegend", false);
}
var cpu = widget("org.kde.plasma.systemmonitor.cpu");
var ram = widget("org.kde.plasma.systemmonitor.memory");
var net = widget("org.kde.plasma.systemmonitor.net");
pie(cpu, "CPU // CORE", "cpu/all/usage", "#B784FF");
pie(ram, "RAM // MEMORY", "memory/physical/usedPercent", "#5BE0EF");
sensors(net, ["network/all/download", "network/all/upload"], []);
setting(net, ["Appearance"], "title", "NET // LINK");
setting(net, ["Appearance"], "showTitle", true);
setting(net, ["Appearance"], "chartFace", "org.kde.ksysguard.linechart");
setting(net, ["SensorColors"], "network/all/download", "#5BE0EF");
setting(net, ["SensorColors"], "network/all/upload", "#E596F6");
setting(net, ["SensorLabels"], "network/all/download", "DOWN");
setting(net, ["SensorLabels"], "network/all/upload", "UP");
setting(net, ["org.kde.ksysguard.linechart", "General"], "lineChartSmooth", true);
setting(net, ["org.kde.ksysguard.linechart", "General"], "rangeAutoY", true);
setting(net, ["org.kde.ksysguard.linechart", "General"], "showLegend", true);
setting(net, ["org.kde.ksysguard.linechart", "General"], "showYAxisLabels", false);
print("Native telemetry panel=" + rail.id + " CPU=" + cpu.id + " RAM=" + ram.id + " NET=" + net.id);
