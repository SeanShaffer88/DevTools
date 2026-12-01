extends AnimatedSprite2D
## Example: point an AnimatedSprite2D at the resource the packer generates.
## After `packer pack`, this scene's asset is only overwritten when the new
## bake passes the regression gate — so this reference never silently breaks.
##
## In the editor: set Sprite Frames to the generated
## res://sprites/knight.spriteframes.tres, or load it at runtime:

func _ready() -> void:
	sprite_frames = load("res://sprites/knight.spriteframes.tres")
	play("idle")
