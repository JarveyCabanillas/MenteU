from app.ports.contracts import OrientationPort, BookingPort
class BookAppointment:
    def __init__(self, repo: BookingPort): self.repo=repo
    def execute(self,user_id,slot_id,modality,accepted,payment,proposal_id=None,payment_method=None,context=''):
        return self.repo.reserve(user_id,slot_id,modality,accepted,payment,proposal_id,payment_method,context)
class OrientStudent:
    def __init__(self, provider: OrientationPort): self.provider=provider
    def execute(self,messages,summary=False): return self.provider.reply(messages,summary)
