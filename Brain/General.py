from models import BrainCell

class General(BrainCell):
    def __init__(self):
        super().__init__(enabled_abilities=[
            'documentation', 
            'code_generation', 
            'variable_management', 
            'memory_management', 
            'plan_management', 
            'advanced_thinking', 
            'agent_communication'])
