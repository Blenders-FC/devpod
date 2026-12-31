// Synchronous reference hold from RL-FIDELITY-010 plus native contact telemetry.
#include <fstream>
#include <gz/sim/components/JointForceCmd.hh>
#include <op3_reference_actuator/servo.hpp>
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
  int repeat = 20;
  op3_reference_actuator::Diagnostics *diag{};
  std::vector<std::string> interfaces;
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
    diag = dynamic_cast<op3_reference_actuator::Diagnostics *>(hardware.get());
    require(diag && hardware->on_activate(rclcpp_lifecycle::State()) ==
            hardware_interface::CallbackReturn::SUCCESS);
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
    require(info.dt == 1ms || info.dt == 500us);
    repeat = 20ms / info.dt;
    if (tick % repeat == 0) {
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
      require(!ecm.Component<comp::JointVelocityCmd>(joints[i]));
      const auto f = diag->forces(i);
      row.insert(row.end(), {f.motor, f.viscous, f.friction, f.rotor_bias,
                 ecm.Component<comp::JointForceCmd>(joints[i])->Data().at(0)});
    }
  }

  void PostUpdate(const gs::UpdateInfo &info, const gs::EntityComponentManager &ecm) override {
    if (info.paused) return;
    ++tick;
    if (tick % (repeat / 10) == 0)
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
    log.flush();
  }
};
GZ_ADD_PLUGIN(Response, gs::System, gs::ISystemConfigure, gs::ISystemPreUpdate,
              gs::ISystemPostUpdate)

#include <gz/sim/Link.hh>
#include <gz/sim/components/ContactSensorData.hh>
#include <gz/sim/components/Pose.hh>
#include <gz/sim/Events.hh>
#include <gz/sim/EventManager.hh>

class Monitor : public gs::System, public gs::ISystemConfigure,
                public gs::ISystemPreUpdate, public gs::ISystemPostUpdate {
  std::vector<gs::Entity> links, joints;
  gs::EventManager *events;
  std::ofstream out, contacts;
  std::vector<double> row;
 public:
  void Configure(const gs::Entity &id,const std::shared_ptr<const sdf::Element>&,
                 gs::EntityComponentManager &ecm,gs::EventManager &ev) override {
    gs::Model model(id);
    events=&ev;
    for(auto name:{"base","l_ank_roll_link","r_ank_roll_link"}) {
      auto link=model.LinkByName(ecm,name);
      links.push_back(link);
      gs::Link(link).EnableVelocityChecks(ecm);
      ecm.ComponentDefault<comp::WorldPose>(link);
    }
    std::ifstream input("input.txt");
    for(int i=0;i<20;++i) {
      std::string name;
      input>>name;
      joints.push_back(model.JointByName(ecm,name));
    }
    out.open("motion.bin",std::ios::binary|std::ios::app);
    contacts.open("contacts.txt",std::ios::app);
    contacts.precision(12);
  }
  void PreUpdate(const gs::UpdateInfo &info,gs::EntityComponentManager &ecm) override {
    if(info.paused) return;
    row={std::chrono::duration<double>(info.simTime).count()};
    for(auto id:joints){
      auto f=ecm.Component<comp::JointForceCmd>(id);
      auto v=ecm.Component<comp::JointVelocityCmd>(id);
      row.push_back(f&&!f->Data().empty()?f->Data()[0]:0);
      row.push_back(v&&!v->Data().empty()?v->Data()[0]:0);
    }
  }
  void PostUpdate(const gs::UpdateInfo &info,const gs::EntityComponentManager &ecm) override {
    if(info.paused) return;
    bool stop=false;
    for(auto id:links) {
      auto p=ecm.Component<comp::WorldPose>(id)->Data();
      auto q=p.Rot();
      auto v=gs::Link(id).WorldLinearVelocity(ecm).value();
      auto w=gs::Link(id).WorldAngularVelocity(ecm).value();
      row.insert(row.end(),{p.Pos().X(),p.Pos().Y(),p.Pos().Z(),q.X(),q.Y(),q.Z(),q.W(),
                            v.X(),v.Y(),v.Z(),w.X(),w.Y(),w.Z()});
      if(id==links[0] && q.RotateVector(gz::math::Vector3d::UnitZ).Z()<std::cos(.55)) stop=true;
    }
    for(auto id:joints) {
      double q=ecm.Component<comp::JointPosition>(id)->Data().at(0);
      double v=ecm.Component<comp::JointVelocity>(id)->Data().at(0);
      const auto &w=ecm.Component<comp::JointTransmittedWrench>(id)->Data();
      row.insert(row.end(),{q,v,w.force().x(),w.force().y(),w.force().z(),
                           w.torque().x(),w.torque().y(),w.torque().z()});
      if(std::abs(v)>100) stop=true;
    }
    ecm.Each<comp::ContactSensorData>([&](const gs::Entity &,const comp::ContactSensorData *data){
      for(auto &contact:data->Data().contact()) {
        for(int i=0;i<contact.position_size();++i) {
          auto p=contact.position(i);
          contacts<<row.front()<<" "<<contact.collision1().name()<<" "<<contact.collision2().name()
                  <<" "<<p.x()<<" "<<p.y()<<" "<<p.z();
          if(i<contact.wrench_size()) {
            auto w=contact.wrench(i).body_1_wrench().force();
            contacts<<" "<<w.x()<<" "<<w.y()<<" "<<w.z();
          }
          contacts<<"\n";
        }
      }
      return true;
    });
    out.write(reinterpret_cast<const char*>(row.data()),row.size()*sizeof(double));
    out.flush(); contacts.flush();
    for(double x:row) if(!std::isfinite(x)) stop=true;
    if(stop){ std::cerr<<"GUARD at "<<row[0]<<" s\n"; events->Emit<gs::events::Stop>(); }
  }
};
GZ_ADD_PLUGIN(Monitor,gs::System,gs::ISystemConfigure,gs::ISystemPreUpdate,gs::ISystemPostUpdate)
