from glob import glob

from setuptools import setup

package_name = "d1_bridge"

setup(
    name=package_name,
    version="0.1.0",
    packages=[package_name],
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
        ("share/" + package_name, ["package.xml"]),
        ("share/" + package_name + "/config", glob("config/*.yaml")),
        ("share/" + package_name + "/launch", glob("launch/*.py")),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    description="ROS 2 bridge for the AGIBOT D1 Ultra / D1 Edu quadruped",
    license="BSD-3-Clause",
    tests_require=["pytest"],
    entry_points={"console_scripts": ["bridge = d1_bridge.bridge_node:main"]},
)
