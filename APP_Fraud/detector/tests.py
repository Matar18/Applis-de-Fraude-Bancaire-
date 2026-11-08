from django.test import TestCase, override_settings
from django.urls import reverse

from . import views
from .models import Transaction

TRANSACTION_SUSPECTE = {
    'montant': 2850, 'heure': 3, 'nb_transactions_24h': 6,
    'distance_domicile': 980, 'pays_etranger': 'on', 'nouvelle_carte': 'on',
}
TRANSACTION_NORMALE = {
    'montant': 42.9, 'heure': 13, 'nb_transactions_24h': 2, 'distance_domicile': 1.5,
}


class ModeleTests(TestCase):
    def test_modele_charge(self):
        self.assertIsNotNone(views.ML_PIPELINE)

    def test_niveaux_de_risque(self):
        cas = [(0.9, "Très élevé"), (0.6, "Élevé"), (0.4, "Modéré"), (0.1, "Faible")]
        for proba, attendu in cas:
            self.assertEqual(Transaction(probabilite_fraude=proba).get_niveau_risque()[0], attendu)


@override_settings(DEMO_MODE=False)
class AnalyseTests(TestCase):
    def test_page_analyse(self):
        self.assertEqual(self.client.get(reverse('detector:predict')).status_code, 200)

    def test_transaction_suspecte_detectee(self):
        reponse = self.client.post(reverse('detector:predict'), TRANSACTION_SUSPECTE)
        self.assertTrue(reponse.context['result']['est_fraud'])
        self.assertEqual(Transaction.objects.count(), 1)

    def test_transaction_normale_legitime(self):
        reponse = self.client.post(reverse('detector:predict'), TRANSACTION_NORMALE)
        self.assertFalse(reponse.context['result']['est_fraud'])

    @override_settings(DEMO_MODE=True)
    def test_mode_demo_n_enregistre_rien(self):
        reponse = self.client.post(reverse('detector:predict'), TRANSACTION_SUSPECTE)
        self.assertIsNotNone(reponse.context['result'])
        self.assertEqual(Transaction.objects.count(), 0)


class PagesTests(TestCase):
    def test_historique_et_dashboard(self):
        Transaction.objects.create(montant=100, heure=12, nb_transactions_24h=1,
                                   distance_domicile=2, est_fraud=True, probabilite_fraude=0.9)
        reponse = self.client.get(reverse('detector:history'), {'filtre': 'fraudes'})
        self.assertEqual(reponse.context['nb_fraud'], 1)
        self.assertEqual(self.client.get(reverse('detector:dashboard')).status_code, 200)
