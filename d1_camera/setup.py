from glob import glob

from setuptools import setup

package_name = "d1_camera"

setup(
    name=package_name,
    version="0.1.0",
    packages=[package_name],
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
        ("share/" + package_name, ["package.xml"]),
        ("share/" + package_name + "/config", glob("config/*")),
        ("share/" + package_name + "/launch", glob("launch/*.py")),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    description="Publishes the AGIBOT D1 built-in camera (RTSP stream) as ROS 2 images",
    license="BSD-3-Clause",
    tests_require=["pytest"],
    entry_points={"console_scripts": ["camera = d1_camera.camera_node:main", "calib_to_orbslam = d1_camera.core:calib_to_orbslam_main"]},
)
