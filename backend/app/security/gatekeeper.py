from enum import Enum
class Risk(str,Enum): SAFE='SAFE'; HIGH_RISK='HIGH_RISK'
HIGH_RISK_ACTIONS={'send_message','delete_file','run_shell','submit_form','publish_content'}
def classify_action(action:str)->Risk: return Risk.HIGH_RISK if action in HIGH_RISK_ACTIONS else Risk.SAFE
def require_approval(action:str)->bool: return classify_action(action)==Risk.HIGH_RISK
