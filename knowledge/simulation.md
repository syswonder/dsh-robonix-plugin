## EmbodiedOSWorld

- Read sim.status first. Do not replace an active scene without consent. The GPU worker renders Filament with Vulkan. sim.goal moves the preview simulator only. It uses simulator state and a grid controller. Voice and text in Robonix Client target a separately configured deployment.
- To make a scene use sim.start with an explicit robot from sim.catalog and sceneJSON as a JSON string. EOW scene.v1 example
  {"schema":"scene.v1","room":{"x":[-4,5],"y":[-3,3],"floor":"wood","windows":["west","east"]},"light":{"time":"17:45","lamps":true},"blocks":[{"block":"plant","name":"fern","at":[3,1.5]}]}

- Use scene.list for the user's saved scenes. Supply savedScene or sceneJSON and a mobile base ID. Never infer the robot from a scene name. Inspect sim.status for cameras, pose and lift state. Use a supported lift stop only when the selected scene exposes an elevator.
- Camera control, driving and repositioning operate on the preview. Verify a deployed package through its service and runtime logs independently.
