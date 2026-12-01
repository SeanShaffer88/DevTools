extends Node
@export var buddy_path: NodePath = NodePath("../Buddy")
func _ready():
	get_node("../Buddy")
Globals.ping()
