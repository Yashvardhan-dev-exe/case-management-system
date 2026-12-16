from django.test import TestCase
from django.urls import reverse

from .forms import ClientForm
from .models import Client

# Create your tests here.


class ClientFormTests(TestCase):
    def test_add_client_form_uses_preferred_service_location_and_omits_waiting_days(self):
        form = ClientForm()

        self.assertEqual(form.fields["location"].label, "Preferred Service Location *")
        self.assertNotIn("waiting_days", form.fields)

    def test_administrator_can_add_a_client_from_the_list_modal(self):
        session = self.client.session
        session.update({"user_id": 1, "role": "Administrator", "name": "Test Administrator"})
        session.save()

        response = self.client.post(reverse("client_list"), {
            "client_name": "Modal Client",
            "date_of_birth": "2020-01-01",
            "gender": "Female",
            "location": "Princeton, TX",
            "diagnosis": "False",
            "insurance": "Aetna",
            "insurance_response": 3,
            "communication_rating": 3,
            "client_urgency": 3,
            "therapy_expected_hours": 0,
            "overall_status": "Inquiry",
        })

        self.assertRedirects(response, reverse("client_list"))
        client = Client.objects.get(client_name="Modal Client")
        self.assertEqual(client.workflow_steps.count(), 27)
