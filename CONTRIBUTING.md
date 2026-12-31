# Contributing

Read the [system map](docs/architecture/system-overview.md) and [project status](docs/project/roadmap.md). Set up the relevant [DevPod target](docs/development/environment-setup.md) and check the root and nested Git working trees before editing. Make changes in the repository that owns the relevant files. The workspace manifest imports dependencies by branch, and local changes may be necessary to reproduce existing results.

For a first contribution, pick one documented limitation, find its source from the [subsystem directory](docs/architecture/overview.md), and agree on how to measure the change. In DevPod, build the affected ROS packages with colcon, run their tests, and inspect the live interfaces for integration changes. Apply the validation steps in the corresponding subsystem guide. For simulation changes, check model load, physics and simulator-to-ROS communication. Retain failed trials and record versions, revisions, local patches, configuration and measurement units. [Verification and research](docs/research/README.md)

Update the page that owns the knowledge and link to it from related guides. Describe observed behavior with its evidence and scope. The [handoff workflow](AGENTS.md#6-knowledge-management) records active work separately from permanent engineering documentation.
