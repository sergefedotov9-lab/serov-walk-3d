extends SceneTree

func _initialize()->void:
    call_deferred("verify")

func station(s:Node3D,p:Vector3,t:Vector3)->void:
    s.teleport_024(p,t)
    for i in range(80):await physics_frame
    assert(s.player.is_on_floor(),"Square station did not land")
    assert(Vector2(s.player.position.x-p.x,s.player.position.z-p.z).length()<20.0,"Square station moved off approach")

func shot(s:Node3D,c:Camera3D,name:String,p:Vector3,h:float,t:Vector3,th:float)->void:
    c.position=s.builder.on_ground(p,h)
    c.look_at(s.builder.on_ground(t,th))
    await process_frame
    await RenderingServer.frame_post_draw
    assert(root.get_texture().get_image().save_png(OS.get_environment("SCREENSHOT_DIR").path_join("square034-"+name+".png"))==OK)

func verify()->void:
    var s:Node3D=load("res://scenes/Main.tscn").instantiate()
    root.add_child(s)
    for i in range(80):await physics_frame
    assert(s.player.is_on_floor(),"Initial square spawn is not grounded")
    assert(s.player.position.distance_to(Vector3(-28,s.player.position.y,32))<20.0,"Incorrect initial spawn")
    var menu_point:Node=null
    for button in s.find_children("*","Button",true,false):
        if button.text=="Телепорт: Преображенская площадь":
            menu_point=button
            break
    assert(menu_point!=null,"Square teleport is missing")
    await station(s,Vector3(10,0,47),Vector3(77,0,37))
    await station(s,Vector3(29,0,-33),Vector3(34,0,-40))
    menu_point.pressed.emit()
    for i in range(80):await physics_frame
    assert(s.player.is_on_floor() and s.player.position.distance_to(Vector3(-28,s.player.position.y,32))<20.0,"Menu teleport failed")
    for item in ["PreobrazhenskyCathedral033","GraniteFountain033","AnimatedWater033","FountainJets033","Rotunda033"]:
        var instances:=s.find_children(item,"Node3D",true,false)
        assert(instances.size()==1,"Missing or duplicate square landmark: "+item)
    var count:=0
    var clusters:=0
    for layer in s.find_children("GroundDetail034","Node3D",true,false):
        count+=int(layer.get_meta("tufts",0))
        for batch in layer.get_children():
            if batch is MultiMeshInstance3D and batch.visibility_range_end==49.0:
                clusters+=1
    assert(count>=3400 and clusters>=12,"Missing grass groups or distance cap")
    var refinements:=0
    for key in s.builder.materials:
        if str(key).begins_with("squarefacade034:"):refinements+=1
    assert(refinements>=8,"Square street facades missing")
    assert(s.builder.materials["square_pavers_033"] is ShaderMaterial,"Paver material missing")
    print("SQUARE034_FEATURES_OK tufts=",count," groups=",clusters," facades=",refinements)
    if DisplayServer.get_name()!="headless":
        var cam:=Camera3D.new()
        cam.fov=64
        s.add_child(cam)
        cam.current=true
        await shot(s,cam,"fountain",Vector3(-35,0,34),1.85,Vector3(42,0,25),6.5)
        await shot(s,cam,"cathedral",Vector3(39,0,58),1.78,Vector3(77,0,37),10.5)
        await shot(s,cam,"aerial",Vector3(-43,0,86),47.0,Vector3(18,0,16),2.5)
        await shot(s,cam,"rotunda",Vector3(14,0,-29),1.78,Vector3(35,0,-40),2.3)
        await shot(s,cam,"path",Vector3(-29,0,30),1.64,Vector3(-7,0,17),1.1)
        print("SQUARE034_RENDER_OK")
    quit()
