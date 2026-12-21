from glob import glob

from setuptools import setup

package_name = "d1_navigation"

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
    install_requires=["setuptools", "pyyaml"],
    zip_safe=True,
    description="2D LiDAR mapping and navigation for the AGIBOT D1 Ultra",
    license="BSD-3-Clause",
    tests_require=["pytest"],
)
