from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from datetime import date

User = get_user_model()


class CustomUserModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )

    def test_user_creation(self):
        self.assertEqual(self.user.username, 'testuser')
        self.assertEqual(self.user.email, 'test@example.com')
        self.assertTrue(self.user.check_password('testpass123'))

    def test_user_str(self):
        self.assertEqual(str(self.user), 'testuser')

    def test_bmi_calculation(self):
        self.user.height = 170  # cm
        self.user.weight = 70   # kg
        self.user.save()
        
        expected_bmi = round(70 / ((170/100) ** 2), 2)
        self.assertEqual(self.user.bmi, expected_bmi)

    def test_bmi_no_data(self):
        self.assertIsNone(self.user.bmi)

    def test_fitness_goal_choices(self):
        self.user.fitness_goal = 'weight_loss'
        self.user.save()
        self.assertEqual(self.user.fitness_goal, 'weight_loss')
        self.assertEqual(self.user.get_fitness_goal_display(), 'Weight Loss')


class UserRegistrationTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.register_url = reverse('accounts:register')

    def test_register_page_status(self):
        response = self.client.get(self.register_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Create Your Account')

    def test_user_registration_valid_data(self):
        data = {
            'username': 'newuser',
            'email': 'newuser@example.com',
            'password1': 'complexpass123',
            'password2': 'complexpass123',
            'date_of_birth': '1990-01-01',
            'height': '175',
            'weight': '75',
            'fitness_goal': 'muscle_gain',
            'bio': 'Test bio'
        }
        
        response = self.client.post(self.register_url, data)
        
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('accounts:login'))
        
        user = User.objects.get(username='newuser')
        self.assertEqual(user.email, 'newuser@example.com')
        self.assertEqual(user.fitness_goal, 'muscle_gain')

    def test_user_registration_invalid_data(self):
        data = {
            'username': '',
            'email': 'invalid-email',
            'password1': '123',
            'password2': '456',
        }
        
        response = self.client.post(self.register_url, data)
        
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username='').exists())

    def test_user_registration_duplicate_email(self):
        User.objects.create_user(
            username='existing',
            email='test@example.com',
            password='testpass123'
        )
        
        data = {
            'username': 'newuser',
            'email': 'test@example.com',
            'password1': 'complexpass123',
            'password2': 'complexpass123',
        }
        
        response = self.client.post(self.register_url, data)
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'This email is already registered.')


class UserLoginTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.login_url = reverse('accounts:login')
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )

    def test_login_page_status(self):
        response = self.client.get(self.login_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Login to Your Account')

    def test_user_login_valid_credentials(self):
        data = {
            'username': 'testuser',
            'password': 'testpass123'
        }
        
        response = self.client.post(self.login_url, data)
        
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('accounts:profile'))

    def test_user_login_with_email(self):
        data = {
            'username': 'test@example.com',
            'password': 'testpass123'
        }
        
        response = self.client.post(self.login_url, data)
        
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('accounts:profile'))

    def test_user_login_invalid_credentials(self):
        data = {
            'username': 'testuser',
            'password': 'wrongpassword'
        }
        
        response = self.client.post(self.login_url, data)
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Invalid username/email or password.')


class UserProfileTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.client.login(username='testuser', password='testpass123')

    def test_profile_page_status(self):
        response = self.client.get(reverse('accounts:profile'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'testuser')
        self.assertContains(response, 'test@example.com')

    def test_profile_page_requires_login(self):
        self.client.logout()
        response = self.client.get(reverse('accounts:profile'))
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, f'{reverse("accounts:login")}?next={reverse("accounts:profile")}')

    def test_edit_profile_page_status(self):
        response = self.client.get(reverse('accounts:edit_profile'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Edit Your Profile')

    def test_edit_profile_valid_data(self):
        data = {
            'username': 'testuser',
            'email': 'test@example.com',
            'date_of_birth': '1990-01-01',
            'height': '180',
            'weight': '80',
            'fitness_goal': 'weight_loss',
            'bio': 'Updated bio'
        }
        
        response = self.client.post(reverse('accounts:edit_profile'), data)
        
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('accounts:profile'))
        
        self.user.refresh_from_db()
        self.assertEqual(self.user.height, 180)
        self.assertEqual(self.user.weight, 80)
        self.assertEqual(self.user.fitness_goal, 'weight_loss')
        self.assertEqual(self.user.bio, 'Updated bio')


class UserLogoutTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.client.login(username='testuser', password='testpass123')

    def test_user_logout(self):
        response = self.client.post(reverse('accounts:logout'))
        
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('accounts:login'))
        
        # Check user is logged out
        response = self.client.get(reverse('accounts:profile'))
        self.assertEqual(response.status_code, 302)


class HomeViewTest(TestCase):
    def setUp(self):
        self.client = Client()

    def test_home_page_status(self):
        response = self.client.get(reverse('accounts:home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Welcome to Fitness Lifestyle System')

    def test_home_page_redirects_authenticated_user(self):
        user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.client.login(username='testuser', password='testpass123')
        
        response = self.client.get(reverse('accounts:home'))
        
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('accounts:profile'))
