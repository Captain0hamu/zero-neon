// Removes only the telemetry panel added in this stage.
var ps = panels();
for (var i = 0; i < ps.length; ++i) {
    ps[i].currentConfigGroup = ["ZeroCustomization"];
    if (ps[i].readConfig("Role", "") === "telemetry") {
        print("Removing telemetry panel " + ps[i].id);
        ps[i].remove();
    }
}
