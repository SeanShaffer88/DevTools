extends SceneTree

var assertions := 0
var failures: Array[String] = []

func check(condition: bool, description: String) -> void:
	assertions += 1
	if not condition:
		failures.append(description)
		push_error(description)

func inspect_meshes(node: Node) -> int:
	var count := 0
	if node is MeshInstance3D:
		count += 1
		check(node.mesh != null and node.mesh.get_surface_count() > 0, "Imported model has mesh surfaces")
	for child in node.get_children():
		count += inspect_meshes(child)
	return count

func _initialize() -> void:
	var manifest: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://assets/manifest.json"))
	check(manifest.files.size() == 39, "Expected original asset manifest")
	var loaded := 0
	for item in manifest.files:
		var path: String = item.path
		if path.ends_with(".svg") or path.ends_with(".png"):
			var texture := load("res://assets/" + path)
			check(texture is Texture2D, path + " imported as texture")
			if texture is Texture2D:
				var image: Image = texture.get_image()
				var expected := 128 if path.ends_with(".png") else 24
				check(image != null and image.get_width() == expected and image.get_height() == expected and not image.get_data().is_empty(), path + " decoded pixels and dimensions")
			loaded += 1
		elif path.ends_with(".wav"):
			var audio := load("res://assets/" + path)
			check(audio is AudioStreamWAV, path + " imported as PCM stream")
			if audio is AudioStreamWAV:
				check(audio.get_length() > 0.05 and audio.mix_rate == 22050, path + " duration and sample rate")
			loaded += 1
		elif path.ends_with(".gltf"):
			var scene := load("res://assets/" + path)
			check(scene is PackedScene, path + " imported as scene")
			if scene is PackedScene:
				var instance: Node = scene.instantiate()
				check(inspect_meshes(instance) > 0, path + " instantiated mesh")
				instance.free()
			loaded += 1
	check(loaded == 35, "All 35 media resources consumed")
	var result := {"passed": failures.is_empty(), "assertions": assertions, "mediaResources": loaded, "failures": failures}
	print("ASSET_IMPORT_RESULT=" + JSON.stringify(result))
	quit(0 if failures.is_empty() else 1)
