from setuptools import setup, find_packages

setup(
    name='snap_unfollow',
    version='1.0.0',
    description='Automated Snapchat unfollowing script using Appium',
    author='Your Name',
    author_email='your.email@example.com',
    packages=find_packages(),
    install_requires=[
        'Appium-Python-Client>=3.0.0',
        'selenium>=4.0.0',
    ],
    python_requires='>=3.8',
    entry_points={
        'console_scripts': [
            # Optional: this allows running the script via a command if converted to a package module
            # 'snap-unfollow=automator:main', 
        ],
    },
)
