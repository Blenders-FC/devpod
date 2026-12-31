// Synchronous fixture. All velocity commands come from the installed hardware plugin.
#include <fstream>
#include <sstream>
#include <gz/plugin/Register.hh>
#include <gz/sim/Model.hh>
#include <gz/sim/System.hh>
#include <gz/sim/Util.hh>
#include <gz/sim/components/JointPosition.hh>
#include <gz/sim/components/JointVelocity.hh>
#include <gz/sim/components/JointVelocityCmd.hh>
#include <gz/sim/components/JointTransmittedWrench.hh>
#include <gz/sim/components/JointAxis.hh>
#include <gz_ros2_control/gz_system_interface.hpp>
#include <hardware_interface/component_parser.hpp>
#include <pluginlib/class_loader.hpp>

namespace gs = gz::sim;
namespace comp = gs::components;
using Hardware = gz_ros2_control::GazeboSimSystemInterface;
using namespace std::chrono_literals;

static void require(bool ok) {
  if (!ok) throw std::runtime_error("fixture invariant failed");
}

class Response : public gs::System, public gs::ISystemConfigure,
                 public gs::ISystemPreUpdate, public gs::ISystemPostUpdate {
  pluginlib::ClassLoader<Hardware> loader{"gz_ros2_control",
      "gz_ros2_control::GazeboSimSystemInterface"};
  rclcpp::Node::SharedPtr node;
  std::shared_ptr<Hardware> hardware;
  std::vector<hardware_interface::CommandInterface> ports;
  std::vector<gs::Entity> joints;
  gs::Entity base;
  std::ifstream trajectory;
  std::ofstream log;
  std::vector<double> row;
  int64_t tick = 0;
  static void checked(hardware_interface::return_type result) {
    require(result == hardware_interface::return_type::OK);
  }

 public:
  void Configure(const gs::Entity &entity, const std::shared_ptr<const sdf::Element> &,
                 gs::EntityComponentManager &ecm, gs::EventManager &) override {
    if (!rclcpp::ok()) rclcpp::init(0, nullptr);
    node = std::make_shared<rclcpp::Node>("isolated_actuator_test");
    node->declare_parameter("hold_joints", true);
    node->declare_parameter("position_proportional_gain", 0.015);
    std::ifstream urdf("fixture.urdf");
    std::stringstream xml;
    xml << urdf.rdbuf();
    auto info = hardware_interface::parse_control_resources_from_urdf(xml.str()).at(0);
    std::map<std::string, gs::Entity> enabled;
    gs::Model model(entity);
    base = model.LinkByName(ecm, "base");
    require(base != gs::kNullEntity);
    for (const auto &joint : info.joints) {
      auto id = model.JointByName(ecm, joint.name);
      require(id != gs::kNullEntity);
      enabled[joint.name] = id;
    }
    hardware = loader.createSharedInstance(info.hardware_plugin_name);
    require(hardware->initSim(node, enabled, info, ecm, 500));
    ports = hardware->export_command_interfaces();
    trajectory.open("input.txt");
    log.open("gazebo.bin", std::ios::binary);
    require(log.good() && ports.size() == 20);
    std::vector<std::string> interfaces;
    for (const auto &port : ports) {
      std::string name;
      trajectory >> name;
      require(port.get_name() == name + "/position");
      interfaces.push_back(port.get_name());
      joints.push_back(enabled.at(name));
    }
    checked(hardware->perform_command_mode_switch(interfaces, {}));
  }

  void PreUpdate(const gs::UpdateInfo &info, gs::EntityComponentManager &ecm) override {
    if (info.paused) return;
    require(info.dt == 1ms);
    if (tick % 20 == 0) {
      for (auto &port : ports) {
        double value;
        require(bool(trajectory >> value));
        require(port.set_value(value));
      }
    }
    checked(hardware->write(rclcpp::Time(info.simTime.count(), RCL_ROS_TIME),
                            rclcpp::Duration(1ms)));
    row.clear();
    row.push_back(std::chrono::duration<double>(info.simTime).count());
    for (size_t i = 0; i < ports.size(); ++i) {
      row.push_back(ports[i].get_optional().value());
      row.push_back(ecm.Component<comp::JointVelocityCmd>(joints[i])->Data().at(0));
    }
  }

  void PostUpdate(const gs::UpdateInfo &info, const gs::EntityComponentManager &ecm) override {
    if (info.paused) return;
    ++tick;
    if (tick % 2 == 0)
      checked(hardware->read(rclcpp::Time(info.simTime.count(), RCL_ROS_TIME),
                             rclcpp::Duration(2ms)));
    for (auto id : joints) {
      row.push_back(ecm.Component<comp::JointPosition>(id)->Data().at(0));
      row.push_back(ecm.Component<comp::JointVelocity>(id)->Data().at(0));
      const auto &torque = ecm.Component<comp::JointTransmittedWrench>(id)->Data().torque();
      auto axis = ecm.Component<comp::JointAxis>(id)->Data().Xyz();
      row.push_back(axis.Dot(gz::math::Vector3d(torque.x(),torque.y(),torque.z())));
    }
    const auto pose = gs::worldPose(base, ecm);
    row.push_back(pose.Pos().Length());
    row.push_back(pose.Rot().Euler().Length());
    log.write(reinterpret_cast<const char *>(row.data()), sizeof(double)*row.size());
    if (tick % 1000 == 0) log.flush();
  }
};
GZ_ADD_PLUGIN(Response, gs::System, gs::ISystemConfigure, gs::ISystemPreUpdate,
              gs::ISystemPostUpdate)
