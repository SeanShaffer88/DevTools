@tool
extends EditorPlugin

const DOCKS = {
 "visual_regression": "vrt", "time_machine": "gstm", "responsive_ui": "ruip",
 "asset_health": "ahd", "dialogue_quest": "dqd", "network_sim": "mns",
 "scene_search": "nlss", "accessibility": "a11y", "export_doctor": "bed"
}
var checks: Array[String] = []
func _enter_tree() -> void:
    call_deferred("verify")
func require(value: bool, label: String) -> void:
    if not value:
        push_error(label)
        get_tree().quit(2)
        return
    checks.append(label)
func docks(node: Node, path: String) -> Array[Node]:
    var found: Array[Node] = []
    if node.get_script() != null and node.get_script().resource_path == path:
        found.append(node)
    for child in node.get_children():
        found.append_array(docks(child, path))
    return found
func path_for(key: String) -> String:
    return "res://addons/%s/ui/%s_dock.gd" % [key, DOCKS[key]]
func verify() -> void:
    await get_tree().create_timer(3).timeout
    require(AudioServer.get_driver_name() == "Dummy", "Dummy audio")
    var base = EditorInterface.get_base_control()
    for key in DOCKS:
        require(EditorInterface.is_plugin_enabled(key), key + " enabled")
        require(docks(base, path_for(key)).size() == 1, key + " unique live dock")
    for key in ["asset_health", "export_doctor"]:
        var dock = docks(base, path_for(key))[0]
        dock._on_run()
        require(dock.get("_results").text.begins_with("Summary:"), key + " actual check results")
    EditorInterface.set_plugin_enabled("asset_health", false)
    await get_tree().process_frame
    await get_tree().process_frame
    require(docks(base, path_for("asset_health")).is_empty(), "disable removes dock")
    EditorInterface.set_plugin_enabled("asset_health", true)
    await get_tree().process_frame
    await get_tree().process_frame
    require(docks(base, path_for("asset_health")).size() == 1, "reenable exactly one dock")
    var f = FileAccess.open(OS.get_environment("DEVTOOLS_TOOLBOX_RESULT"), FileAccess.WRITE)
    f.store_string(JSON.stringify({"valid": true, "nonce": OS.get_environment("DEVTOOLS_TOOLBOX_NONCE"), "checks": checks}))
    f.close()
    get_tree().quit(0)
