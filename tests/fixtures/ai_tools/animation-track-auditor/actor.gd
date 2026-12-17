extends Node2D

func _ready() -> void:
	$AnimationPlayer.play("walk")
	$AnimationPlayer.play("ghost")

func hit() -> void:
	pass
