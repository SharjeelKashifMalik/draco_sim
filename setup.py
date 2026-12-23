from glob import glob

from setuptools import find_packages, setup

package_name = 'draco_sim'

setup(
    name=package_name,
    version='0.1.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/launch', glob('launch/*.launch.py')),
        ('share/' + package_name + '/sample_data', glob('sample_data/*.csv')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Sharjeel Malik',
    maintainer_email='skmsafdar@gmail.com',
    description='ROS 2 simulation of a liquid rocket engine test stand',
    license='Apache-2.0',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            'sensor_replay = draco_sim.sensor_replay:main',
            'valve = draco_sim.valve:main',
            'sequencer = draco_sim.sequencer:main',
            'redline_monitor = draco_sim.redline_monitor:main',
        ],
    },
)
