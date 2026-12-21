from glob import glob

from setuptools import setup

package_name = "d1_detection"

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
    description="YOLOv8 object detection on the RK3588 NPU (RKNN) for the AGIBOT D1",
    license="BSD-3-Clause",
    tests_require=["pytest"],
    entry_points={"console_scripts": ["detector = d1_detection.detector_node:main"]},
)
