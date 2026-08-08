# Developer container for BlendersFC
## Setup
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

 
2. Install [docker](https://docs.docker.com/engine/install/ubuntu/)

3. Setup [Nvidia Container Toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html)

## Install
1. Install [devpod](https://devpod.sh/)
3. Run
```
devpod provider add docker
```
2. Clone this repo
3. Run in base dir of repo
```
devpod up .
```
5. Wait for build (takes a while) 
6. ssh devpod_name that appears at the end of the logs when it finishes building the container (should auto complete with tab key)
## Tips and troubleshooting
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
3. If your host machine dies during compilation, run this this flag
```
colcon build --executor sequential
```
4. Remember to:
```
source /opt/ros/jazzy/setup.bash
source install/setup.bash
```
each time you open a terminal. 

5. To test installation with gazebo, run this
```
ros2 launch src/ROBOTIS-OP3-Simulations/op3_gazebo_ros2/launch/robot_sim.launch.py
```
![alt text](image.png)
And op3_manager to send the robot to the initial position
```
ros2 launch op3_manager op3_simulation.launch.py
```
![alt text](image-1.png)
