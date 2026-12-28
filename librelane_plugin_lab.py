"""Lab only: a step that measures setup, hold and slow edges with the planned (global) routes, then the trial run stops."""
import os
from librelane.steps import Step
from librelane.steps.openroad import ResizerTimingPostGRT

HERE = os.path.dirname(os.path.abspath(__file__))


@Step.factory.register()
class LabCheck(ResizerTimingPostGRT):
    id = "Project.LabCheck"
    name = "Lab check with planned routes"

    def get_script_path(self):
        return os.path.join(HERE, "scripts", "lab_check.tcl")
