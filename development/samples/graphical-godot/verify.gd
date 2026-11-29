# Original MIT. Actual graphics/input adapter, not physical keyboard certification.
# API: https://docs.godotengine.org/en/stable/classes/class_input.html
extends SceneTree
var checks: Array[String] = []
var output := ""
func _initialize() -> void:
	output = OS.get_environment("DEVTOOLS_GRAPHICS_RESULT")
	call_deferred("run")
func require(condition: bool, label: String) -> void:
	if not condition:
		var result := {"valid": false, "error": label, "checks": checks}
		FileAccess.open(output, FileAccess.WRITE).store_string(JSON.stringify(result))
		push_error(label)
		quit(2)
		return
	checks.append(label)
func key(code: int) -> void:
	var event := InputEventKey.new()
	event.keycode = code
	event.pressed = true
	Input.parse_input_event(event)
	Input.flush_buffered_events()
	await process_frame
	event = InputEventKey.new()
	event.keycode = code
	event.pressed = false
	Input.parse_input_event(event)
	Input.flush_buffered_events()
	await process_frame
func run() -> void:
	root.size = Vector2i(640, 400)
	var scene = load("res://main.tscn").instantiate()
	root.add_child(scene)
	current_scene = scene
	for frame in range(20):
		await process_frame
	require(DisplayServer.get_name() != "headless", "actual window display backend")
	require(AudioServer.get_driver_name() == "Dummy", "audio driver is Dummy")
	require(scene.bodies.size() == 2, "canonical physics scene loaded")
	await RenderingServer.frame_post_draw
	var image := root.get_texture().get_image()
	require(image.get_width() == 640 and image.get_height() == 400, "rendered viewport dimensions")
	var warm_pixels := 0
	var blue_pixels := 0
	for y in range(image.get_height()):
		for x in range(image.get_width()):
			var p := image.get_pixel(x, y)
			if p.r > .25 and p.r > p.b * 1.4: warm_pixels += 1
			if p.b > .25 and p.b > p.r * 1.4: blue_pixels += 1
	require(warm_pixels > 20 and blue_pixels > 20, "both original colored bodies rendered")
	image.save_png(output.get_base_dir().path_join("viewport.png"))
	await key(KEY_SPACE)
	require(paused, "injected Space pauses actual scene")
	var positions: Array[Vector3] = []
	for body in scene.bodies: positions.append(body.position)
	for frame in range(10): await process_frame
	var stable := true
	for i in range(scene.bodies.size()): stable = stable and scene.bodies[i].position.is_equal_approx(positions[i])
	require(stable, "paused bodies remain stationary")
	await key(KEY_SPACE)
	require(not paused, "injected Space resumes actual scene")
	var old_id: int = scene.get_instance_id()
	await key(KEY_R)
	for frame in range(3): await process_frame
	scene = current_scene
	require(scene != null and scene.get_instance_id() != old_id, "injected R reloads canonical scene")
	require(scene.bodies.size() == 2 and scene.bodies[0].position.y > 3.0, "reset restored initial rigid bodies")
	var result := {"valid": true, "checks": checks, "nonce": OS.get_environment("DEVTOOLS_GRAPHICS_NONCE"), "engine": Engine.get_version_info().string, "display": DisplayServer.get_name(), "renderer": RenderingServer.get_current_rendering_method(), "adapter": RenderingServer.get_video_adapter_name(), "audio": AudioServer.get_driver_name(), "warmPixels": warm_pixels, "bluePixels": blue_pixels, "quitInputIssued": true, "limitations": ["Injected engine input, not physical keyboard", "One host graphics adapter; not OS network denial or accessibility certification"]}
	FileAccess.open(output, FileAccess.WRITE).store_string(JSON.stringify(result))
	await key(KEY_ESCAPE)
	# If the actual Escape handler does not quit, the outer process deadline fails.
