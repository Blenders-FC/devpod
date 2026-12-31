# BlendersFC OP3 robot soccer simulation

BlendersFC develops a simulation workspace for the ROBOTIS OP3, a small humanoid robot. Try walking and turning a virtual OP3, inspect its joint and sensor data, and study how controllers and simulators affect its motion.

Gazebo provides the soccer-field environment, robot and ball placement tools, and a tested empty-world walking workflow. Native MuJoCo provides a single-robot, ball-free walking baseline with ROS 2 velocity commands, joint state, inertial measurements and simulation time. [Current capabilities and limits](docs/project/roadmap.md)

- New to robotics? [Start Here](docs/getting-started/start-here.md)
- Ready to run a simulation? [Set up DevPod](docs/development/environment-setup.md) and follow the [first simulation tutorial](docs/getting-started/first-simulation.md).
- Looking for implementation, evidence or decisions? [Documentation index](docs/README.md)
- Working on the project? [Contribution guide](CONTRIBUTING.md) · [Agent instructions](AGENTS.md)

# Developer container for BlendersFC (Legacy)
## Setup (only if you have a Nvidia GPU)
1. Install nvidia drivers
```
sudo apt update
```
See recommended drivers for your system
```
ubuntu-drivers devices
```
```
sudo ubuntu-drivers autoinstall
```
or install directly recommended version
```
sudo apt install nvidia-driver-XXX
```
Reboot and check if the driver is installed correctly
```
nvidia-smi
```

3. Setup [Nvidia Container Toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html)

## Install
1. Install [devpod](https://devpod.sh/) CLI tool
2. Install [docker](https://docs.docker.com/engine/install/ubuntu/) using apt repository (recommended), then follow the post-installation steps: Manage Docker as a non-root user up to step 4.
3. Run
```
devpod provider add docker
```
2. Clone this repo (recommended to create a new folder for it)
```
mkdir -p ~/blenders_ws && cd ~/blenders_ws
git clone https://github.com/Blenders-FC/devpod.git
```
3. Go to the devpod folder
```
cd devpod
```
4. If you have a Nvidia GPU, use this command: 
```
devpod up . \
    --id blenders \
    --devcontainer-path .devcontainer/devcontainer.json
```
In case you don't have a Nvidia GPU, use this command:
```
devpod up . \
    --id blenders-nogpu \
    --devcontainer-path .devcontainer/devcontainer-nogpu.json
```
5. Wait for build (takes a while). When finished, you should see a message like this:
```
12:37:34 info Run 'ssh blenders-nogpu.devpod' to ssh into the devcontainer
12:37:34 info Starting vscode in browser mode at http://localhost:10800/?folder=/home/ws-no-gpu
12:37:34 info Setting up backhaul SSH connection
12:37:36 done Successfully opened http://localhost:10800/?folder=/home/ws-no-gpu
12:37:36 info Successfully started vscode in browser mode. Please keep this terminal open as long as you use VSCode browser version
12:37:38 error Error port forwarding localhost:10800:10800: listen tcp 127.0.0.1:10800: bind: address already in use
```
If you have vscode installed, a new window should open automatically. If not, you can open your browser and go to the link that appears in the logs. You can also use the ssh command that appears in the logs to connect to the devcontainer.
6. Use the ssh command that appears at the end of the logs (should auto complete with tab key)
## Basic usage
1. If terminal looks like this
```
$
```
  and want to change it, run to change to bash terminal.
```
bash
``` 

2. If running
```
colcon build
```
   from ws fails with error: 
```
--- stderr: op3_online_walking_module_msgs CMake Error: 
The current CMakeCache.txt directory /home/ws/build/op3_online_walking_module_msgs/CMakeCache.txt 
is different than the directory /workspace/build/op3_online_walking_module_msgs where CMakeCache.txt was created. 
This may result in binaries being created in the wrong place. 
If you are not sure, reedit the CMakeCache.txt CMake Error: The source directory "/workspace/src/op3_msgs/op3_online_walking_module_msgs" does not exist.
```
  run and retry
```
rm -rf build install log
```
If it fails with

```
--- stderr: op3_ball_detector               
In file included from /home/ws-no-gpu/src/ROBOTIS-OP3-Demo/op3_ball_detector/src/ball_detector.cpp:22:
/home/ws-no-gpu/src/ROBOTIS-OP3-Demo/op3_ball_detector/include/op3_ball_detector/ball_detector.h:45:10: fatal error: cv_bridge/cv_bridge.h: No such file or directory
   45 | #include <cv_bridge/cv_bridge.h>
      |          ^~~~~~~~~~~~~~~~~~~~~~~
compilation terminated.
```
open the specified file and change the include to
```
#include <cv_bridge/cv_bridge.hpp>
```
![alt text](image-6.png)
Save and rebuild the workspace with `colcon build` and source the workspace again.

3. If your host machine dies during compilation, run this this flag
```
colcon build --executor sequential
```
4. Remember to:
```
source /opt/ros/jazzy/setup.bash && source install/setup.bash
```
each time you open a terminal. 

## Gazebo simulation

6. You must change one of the configuration files to use the correct robot mode with the gui demo. 

Open `src/ROBOTIS-OP3-Tools/op3_gui_demo/config/gui_config.yaml` 

change line 3 `gui_config: "/home/ws/blenders_ws/src/ROBOTIS-OP3-Tools/op3_gui_demo/config/gui_config_raw.yaml"` 

to the output of the command `realpath src/ROBOTIS-OP3-Tools/op3_gui_demo/config/gui_config_raw.yaml` 

In my case it was `/home/ws-no-gpu/src/ROBOTIS-OP3-Tools/op3_gui_demo/config/gui_config_raw.yaml`

![alt text](image-7.png)

and rebuild the workspace with `colcon build` and source the workspace again.

If you don't have a Nvidia GPU, it's highly recommended to change the launch file to use the headless version of Gazebo, if you don't do this the simulation may not be slow af.

Open `src/ROBOTIS-OP3-Simulations/op3_gazebo_ros2/launch/robot_sim.launch.py` and add the `-s` argument to the gazebo IncludeLaunchDescription, like this:
![alt text](image-8.png)

Recompile the workspace with `colcon build` and source the workspace again.

5. To test installation with gazebo, run this
```
export OP3_GAZEBO_PATH="$(realpath src/ROBOTIS-OP3-Simulations/op3_gazebo_ros2)"

export GZ_SIM_RESOURCE_PATH="$OP3_GAZEBO_PATH:$OP3_GAZEBO_PATH/worlds:$(realpath src/ROBOTIS-OP3-Simulations)"
```
And to launch it in the same terminal, run this (Nvidia GPU required for this)
```
ros2 launch op3_gazebo_ros2 robot_sim.launch.py
```

Or (if you don't have a Nvidia GPU) run this instead
```
env -u LIBGL_ALWAYS_SOFTWARE \
ros2 launch op3_gazebo_ros2 robot_sim.launch.py
```
![alt text](image-4.png)
In case you don't have a Nvidia GPU, you will only use the rviz2 plugin to visualize the robot, if you do have one you can also so this. But first you need a couple configuration to access the rendering resources of your host machine. Run this in another terminal (host machine, not devcontainer):

Create the Xauthority file
```
docker exec blenders-no-gpu touch /home/<user>/.Xauthority

docker exec blenders-no-gpu chown <user>:<user> /home/<user>/.Xauthority
```
Transfer the authorization cookie
``` 
xauth nlist "$DISPLAY" | \
sed -e 's/^..../ffff/' | \
docker exec -i blenders-no-gpu \
xauth -f /home/vicman/.Xauthority nmerge -
```
Set the environment variables inside DevPod
```
export DISPLAY=:0
export XAUTHORITY=/home/vicman/.Xauthority
```

This in another terminal, while gazebo is running
```
ros2 run soccer_field_viz field_visualizer
```
Another: 
```
ros2 run gazebo_pose_tf gazebo_pose_tf_node --ros-args -p use_sim_time:=true
```
And another to run rviz: 
```
rviz2
```

You're going to see something like this: 
![alt text](image-9.png)

Click Add button lower left corner, and add MarkerArray, Marker, and RobotModel

![alt text](image-10.png)

Open the MarkerArray and change the Topic to `/soccer_field/markers`, open the Marker and change the Topic to `/soccer_ball/marker`, and open the RobotModel and change the Description Topic to `robot_description`.

![alt text](image-11.png)

Now with the robot set up, let's call op3_manager to send the robot to the initial position
```
ros2 launch op3_manager op3_simulation.launch.py
```
!![alt text](image-5.png)

7. To move the robot using the gui demo, launch this while gazebo and op3_manager are running
```
ros2 launch op3_gui_demo op3_demo.launch.py
```
![alt text](image-2.png)

8. Select walking_module and then click in the Walking menu, inputs these parameters and click Apply, after that click Start. 

![alt text](image-3.png)