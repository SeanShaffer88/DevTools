extends Node3D

var bodies: Array[RigidBody3D] = []
var contacts: Dictionary = {}
var fell: Dictionary = {}
var ticks := 0
var failures: Array[String] = []
var assertions := 0
var testing := false

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	testing = "--self-test" in OS.get_cmdline_user_args()
	var floor_body := StaticBody3D.new()
	floor_body.name = "Floor"
	floor_body.collision_layer = 1
	floor_body.collision_mask = 2
	add_child(floor_body)
	var floor_shape := BoxShape3D.new()
	floor_shape.size = Vector3(12, 0.5, 12)
	attach_geometry(floor_body, floor_shape, Vector3(0, -0.25, 0), Color(0.25, 0.35, 0.43))
	for i in range(2):
		var body := RigidBody3D.new()
		body.process_mode = Node.PROCESS_MODE_PAUSABLE
		body.name = "Sphere" if i == 0 else "Box"
		body.collision_layer = 2
		body.collision_mask = 1 | 2
		body.contact_monitor = true
		body.max_contacts_reported = 8
		body.physics_material_override = PhysicsMaterial.new()
		body.physics_material_override.friction = 0.8
		body.physics_material_override.bounce = 0.2
		body.linear_damp = 0.25
		body.angular_damp = 0.5
		add_child(body)
		var shape: Shape3D
		if i == 0:
			var sphere := SphereShape3D.new()
			sphere.radius = 0.5
			shape = sphere
		else:
			var box := BoxShape3D.new()
			box.size = Vector3.ONE
			shape = box
		attach_geometry(body, shape, Vector3.ZERO, Color(1, 0.65, 0.12) if i == 0 else Color(0.2, 0.7, 0.95))
		body.position = Vector3(-1.5 + 3.0 * i, 4.0 + i, 0)
		body.body_entered.connect(func(other: Node):
			if other == floor_body:
				contacts[body.name] = true)
		bodies.append(body)
	var camera := Camera3D.new()
	add_child(camera)
	camera.position = Vector3(8, 7, 11)
	camera.look_at(Vector3(0, 1.5, 0))
	var light := DirectionalLight3D.new()
	light.rotation_degrees = Vector3(-55, -25, 0)
	add_child(light)
	var canvas := CanvasLayer.new()
	add_child(canvas)
	var label := Label.new()
	label.text = "Offline Physics Lab\nR: Reset   Space: Pause   Escape: Exit\nJolt rigid bodies: gravity, collision, friction and bounce"
	label.position = Vector2(24, 20)
	label.add_theme_font_size_override("font_size", 20)
	canvas.add_child(label)
	if testing:
		check(ProjectSettings.get_setting("physics/3d/physics_engine") == "Jolt Physics", "Jolt selected")
		check(bodies.size() == 2, "Two real rigid bodies created")
		print("PHYSICS_SELF_TEST_STARTED")
		probe_pause_resume()

func probe_pause_resume() -> void:
	for frame in range(30):
		await get_tree().physics_frame
	var key := InputEventKey.new()
	key.keycode = KEY_SPACE
	key.pressed = true
	Input.parse_input_event(key)
	Input.flush_buffered_events()
	await get_tree().process_frame
	await get_tree().process_frame
	check(get_tree().paused, "Space pauses the tree")
	# Allow the already queued physics notification to finish before snapshotting.
	await get_tree().process_frame
	var positions: Array[Vector3] = []
	for body in bodies:
		positions.append(body.position)
	for frame in range(8):
		await get_tree().process_frame
	var stationary := true
	for index in range(bodies.size()):
		stationary = stationary and bodies[index].position.is_equal_approx(positions[index])
	check(stationary, "Rigid bodies stay still while paused")
	key.pressed = false
	Input.parse_input_event(key)
	Input.flush_buffered_events()
	key.pressed = true
	Input.parse_input_event(key)
	Input.flush_buffered_events()
	await get_tree().process_frame
	await get_tree().process_frame
	check(not get_tree().paused, "Space resumes from paused tree")

func attach_geometry(parent: Node3D, shape: Shape3D, offset: Vector3, color: Color) -> void:
	var collision := CollisionShape3D.new()
	collision.shape = shape
	collision.position = offset
	parent.add_child(collision)
	var visual := MeshInstance3D.new()
	if shape is SphereShape3D:
		var mesh := SphereMesh.new()
		mesh.radius = 0.5
		mesh.height = 1.0
		visual.mesh = mesh
	else:
		var mesh := BoxMesh.new()
		mesh.size = (shape as BoxShape3D).size
		visual.mesh = mesh
	visual.position = offset
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	visual.material_override = material
	parent.add_child(visual)

func _unhandled_key_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		if event.keycode == KEY_ESCAPE:
			get_tree().quit()
		elif event.keycode == KEY_R:
			get_tree().paused = false
			get_tree().reload_current_scene()
		elif event.keycode == KEY_SPACE:
			get_tree().paused = not get_tree().paused

func _physics_process(_delta: float) -> void:
	if not testing or get_tree().paused:
		return
	ticks += 1
	for body in bodies:
		if body.position.y < 3.0:
			fell[body.name] = true
	if ticks == 360:
		for body in bodies:
			check(fell.get(body.name, false), str(body.name) + " fell under gravity")
			check(contacts.get(body.name, false), str(body.name) + " contacted the floor")
			check(body.position.is_finite() and body.linear_velocity.is_finite(), str(body.name) + " state finite")
			check(body.position.y > 0.3 and body.position.y < 0.8, str(body.name) + " rests above floor")
			check(body.linear_velocity.length() < 0.15, str(body.name) + " settled")
		var result := {"assertions": assertions, "failures": failures, "ticks": ticks, "passed": failures.is_empty()}
		print("PHYSICS_SELF_TEST_RESULT=" + JSON.stringify(result))
		get_tree().quit(0 if failures.is_empty() else 1)

func check(condition: bool, description: String) -> void:
	assertions += 1
	if not condition:
		failures.append(description)
		push_error(description)
