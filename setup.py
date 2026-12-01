from setuptools import setup, find_packages

WHEELS_URL = "https://tuteur.mgi.polymtl.ca/mth6602"
SIMULATOR_WHEEL = "multimodalsim-0.0.2-py3-none-any.whl"
VIEWER_WHEEL = "multimodalsim_viewer-0.0.1-py3-none-any.whl"

setup(
    name="realtime-taxi-routing",
    version="0.0.1",
    packages=find_packages(),
    url="https://github.com/lab-core/realtime-routing",
    license="",
    author="Elahe Amiri",
    author_email="elahe.amiri@polymtl.ca",
    description="Real-time taxi routing system with multimodal simulator integration.",
    python_requires=">=3.13",  # required by multimodalsim-viewer
    install_requires=[
        # Private simulator and viewer builds, referenced by URL so that pip never picks
        # the unrelated packages published on PyPI under the same names.
        f"multimodalsim @ {WHEELS_URL}/{SIMULATOR_WHEEL}",
        f"multimodalsim-viewer @ {WHEELS_URL}/{VIEWER_WHEEL}",
        "wheel>=0.36.0",
        "setuptools>=50.0.0",
        "pip>=21.0",
        "tabulate",
        "scipy",
        "matplotlib",
        "seaborn",
        "gurobipy",
        "shapely",
        "torch",  # imported unconditionally by src/solvers/dqn_solver.py
    ],
    include_package_data=True,
)
