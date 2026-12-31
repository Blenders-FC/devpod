# Engineering decisions

The [engineering decision records](../docs/decisions/README.md) own the technical history and links to the evidence. The [legacy decision log](../docs/archive/DECISIONS.md) preserves the original DEV, RL and MJ entries. Keep project execution state in [CURRENT_TASK.md](CURRENT_TASK.md) and its linked task record.

## MJ-ROS-003 — Native soccer composition and reset ownership

Keep the native reference as the launch default. Compose field visuals and a free sphere in memory, preserving the archived robot policy and robot-floor contacts. Stage each placement on a separate simulation state, then commit through the state owner at a policy boundary. [Decision and rationale](../docs/decisions/README.md#mj-ros-003--compose-soccer-around-the-native-walker)
