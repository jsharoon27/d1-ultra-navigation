from glob import glob

from setuptools import setup

package_name = "d1_tag_localization"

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
    description="Metric localisation of the AGIBOT D1 from AprilTags seen by its built-in camera",
    license="BSD-3-Clause",
    tests_require=["pytest"],
    entry_points={"console_scripts": ["tag_localizer = d1_tag_localization.localizer_node:main"]},
)
