from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.actions import SetEnvironmentVariable
from launch.launch_description_sources import PythonLaunchDescriptionSource

from launch_ros.actions import Node

from ament_index_python.packages import get_package_share_directory

import os
import xacro


def generate_launch_description():

    pkg_ros_gz_sim = get_package_share_directory("ros_gz_sim")

    pkg_solar_tracker = get_package_share_directory(
        "solar_tracker_description"
    )

    # Process Xacro
    xacro_file = os.path.join(
        pkg_solar_tracker,
        "urdf",
        "solar_tracker.urdf.xacro"
    )

    robot_description = xacro.process_file(
        xacro_file
    ).toxml()

    # IMPORTANT:
    # Gazebo must see the directory that contains
    # solar_tracker_description/
    gz_resource_path = SetEnvironmentVariable(
        name="GZ_SIM_RESOURCE_PATH",
        value=os.path.dirname(pkg_solar_tracker)
    )

    # Gazebo Harmonic
    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(
                pkg_ros_gz_sim,
                "launch",
                "gz_sim.launch.py"
            )
        ),
        launch_arguments={
            "gz_args": "-r empty.sdf"
        }.items()
    )

    # Robot State Publisher
    rsp = Node(
        package="robot_state_publisher",
        executable="robot_state_publisher",
        parameters=[{
            "robot_description": robot_description
        }],
        output="screen"
    )

    # Spawn Robot
    spawn = Node(
        package="ros_gz_sim",
        executable="create",
        arguments=[
            "-name", "solar_tracker",
            "-topic", "/robot_description",
            "-x", "0",
            "-y", "0",
            "-z", "1"
        ],
        output="screen"
    )

    return LaunchDescription([
        gz_resource_path,
        gazebo,
        rsp,
        spawn
    ])
