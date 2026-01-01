from rest_framework import serializers
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from .models import User, PatientProfile, DoctorProfile, Appointment, Notification, MedicalDocument, MedicalRecord, Conversation, Message
from django.utils import timezone

class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=False)

    class Meta:
        model = User
        fields = ["id", "username", "email", "first_name", "last_name", 
                 "phone", "role", "password", "is_active", "date_of_birth", "address"]
        extra_kwargs = {
            'password': {'write_only': True},
            'is_active': {'read_only': True}
        }

    def create(self, validated_data):
        password = validated_data.pop("password", None)
        user = super().create(validated_data)
        if password:
            user.set_password(password)
            user.save()
        return user

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)
        user = super().update(instance, validated_data)
        if password:
            user.set_password(password)
            user.save()
        return user

class PatientProfileSerializer(serializers.ModelSerializer):
    user = UserSerializer()

    class Meta:
        model = PatientProfile
        fields = ['id', 'user', 'blood_type', 'allergies', 
                 'emergency_contact', 'emergency_phone', 'height', 'weight']
        read_only_fields = ['id']

    def create(self, validated_data):
        user_data = validated_data.pop('user')
        password = user_data.pop('password', None)
        
        # Créer l'utilisateur
        user = User.objects.create(**user_data)
        if password:
            user.set_password(password)
            user.save()
        
        # Créer le profil patient
        patient_profile = PatientProfile.objects.create(user=user, **validated_data)
        return patient_profile

class DoctorProfileSerializer(serializers.ModelSerializer):
    user = UserSerializer()
    speciality_name = serializers.CharField(source='speciality.name', read_only=True)

    class Meta:
        model = DoctorProfile
        fields = ['id', 'user', 'speciality', 'speciality_name', 'license_number', 
                 'city', 'location',
                 'years_of_experience', 'consultation_fee', 
                 'is_available', 'bio']
        read_only_fields = ['id']

# Serializers pour l'authentification
class RegisterPatientSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150, required=True)
    email = serializers.EmailField(required=True)
    password = serializers.CharField(write_only=True, required=True)
    first_name = serializers.CharField(max_length=30, required=False, allow_blank=True, allow_null=True)
    last_name = serializers.CharField(max_length=150, required=False, allow_blank=True, allow_null=True)
    phone = serializers.CharField(max_length=20, required=False, allow_blank=True, allow_null=True)
    blood_type = serializers.CharField(max_length=10, required=False, allow_blank=True, allow_null=True)
    allergies = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    emergency_contact = serializers.CharField(max_length=100, required=False, allow_blank=True, allow_null=True)
    emergency_phone = serializers.CharField(max_length=20, required=False, allow_blank=True, allow_null=True)

    def validate_password(self, value):
        validate_password(value)
        return value

    def validate_email(self, value):
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("Cet email est déjà utilisé.")
        return value

    def validate_username(self, value):
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError("Ce nom d'utilisateur est déjà pris.")
        return value

    def create(self, validated_data):
        # Extraire les données du patient
        blood_type = validated_data.pop('blood_type', '')
        allergies = validated_data.pop('allergies', '')
        emergency_contact = validated_data.pop('emergency_contact', '')
        emergency_phone = validated_data.pop('emergency_phone', '')
        
        # Créer l'utilisateur
        password = validated_data.pop('password')
        user = User.objects.create(
            **validated_data,
            role=User.Roles.PATIENT,
            is_active=True
        )
        user.set_password(password)
        user.save()
        
        # Créer le profil patient
        patient_profile = PatientProfile.objects.create(
            user=user,
            blood_type=blood_type or None,
            allergies=allergies or None,
            emergency_contact=emergency_contact or None,
            emergency_phone=emergency_phone or None
        )
        
        return patient_profile

class RegisterDoctorSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150, required=True)
    email = serializers.EmailField(required=True)
    password = serializers.CharField(write_only=True, required=True)
    first_name = serializers.CharField(max_length=30, required=False, allow_blank=True, allow_null=True)
    last_name = serializers.CharField(max_length=150, required=False, allow_blank=True, allow_null=True)
    phone = serializers.CharField(max_length=20, required=False, allow_blank=True, allow_null=True)
    license_number = serializers.CharField(max_length=50, required=True)
    specialty = serializers.CharField(required=True)
    address = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    city = serializers.CharField(max_length=100, required=False, allow_blank=True, allow_null=True)
    location = serializers.CharField(max_length=200, required=False, allow_blank=True, allow_null=True)
    bio = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    consultation_fee = serializers.DecimalField(max_digits=10, decimal_places=2, required=False, default=0)

    def validate_password(self, value):
        validate_password(value)
        return value

    def validate_email(self, value):
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("Cet email est déjà utilisé.")
        return value

    def validate_username(self, value):
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError("Ce nom d'utilisateur est déjà pris.")
        return value
        
    def validate_license_number(self, value):
        if DoctorProfile.objects.filter(license_number=value).exists():
            raise serializers.ValidationError("Ce numéro de licence est déjà utilisé.")
        return value

    def create(self, validated_data):
        # Extraire les données du médecin
        license_number = validated_data.pop('license_number')
        specialty_name = validated_data.pop('specialty')
        address = validated_data.pop('address', '')
        city = validated_data.pop('city', '')
        location = validated_data.pop('location', '')
        bio = validated_data.pop('bio', '')
        consultation_fee = validated_data.pop('consultation_fee', 0)
        
        # Créer l'utilisateur
        password = validated_data.pop('password')
        user = User.objects.create(
            **validated_data,
            address=address,
            role=User.Roles.DOCTOR,
            is_active=True
        )
        user.set_password(password)
        user.save()
        
        # Gérer la spécialité (Get or Create)
        from .models import Speciality
        speciality_obj, _ = Speciality.objects.get_or_create(
            name=specialty_name,
            defaults={'description': f'Spécialité : {specialty_name}'}
        )

        # Créer le profil médecin
        doctor_profile = DoctorProfile.objects.create(
            user=user,
            speciality=speciality_obj,
            license_number=license_number,
            city=city,
            location=location,
            bio=bio,
            consultation_fee=consultation_fee
        )
        
        return doctor_profile

class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField(required=True)
    password = serializers.CharField(write_only=True, required=True)

    def validate(self, data):
        email = data.get('email')
        password = data.get('password')
        
        # Trouver l'utilisateur par email
        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            raise serializers.ValidationError("Identifiants incorrects.")
        
        # Vérifier le mot de passe
        if not user.check_password(password):
            raise serializers.ValidationError("Identifiants incorrects.")
        
        # Vérifier si l'utilisateur est actif
        if not user.is_active:
            raise serializers.ValidationError("Ce compte est désactivé.")
        
        data['user'] = user
        return data

class AppointmentSerializer(serializers.ModelSerializer):
    doctor_name = serializers.CharField(source='doctor.user.get_full_name', read_only=True)
    patient_name = serializers.CharField(source='patient.user.get_full_name', read_only=True)
    specialty = serializers.CharField(source='doctor.speciality.name', read_only=True)

    class Meta:
        model = Appointment
        fields = [
            'id', 'doctor', 'patient', 'doctor_name', 'patient_name', 
            'specialty', 'date', 'duration', 'status', 'reason', 
            'notes_patient', 'created_at'
        ]
        read_only_fields = ['id', 'doctor', 'patient', 'status', 'created_at', 'notes_patient']

class MedicalDocumentSerializer(serializers.ModelSerializer):
    doctor_name = serializers.CharField(source='doctor.user.get_full_name', read_only=True, allow_null=True)
    file_url = serializers.SerializerMethodField()

    class Meta:
        model = MedicalDocument
        fields = [
            'id', 'title', 'document_type', 'description', 
            'file', 'file_url', 'doctor', 'doctor_name', 
            'uploaded_by', 'created_at'
        ]
        read_only_fields = ['id', 'created_at', 'doctor_name', 'file_url']

    def get_file_url(self, obj):
        if obj.file:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.file.url)
            return obj.file.url
        return None
        
class MedicalRecordSerializer(serializers.ModelSerializer):
    doctor_name = serializers.CharField(source='doctor.user.get_full_name', read_only=True)
    
    class Meta:
        model = MedicalRecord
        fields = [
            'id', 'patient', 'doctor', 'doctor_name', 'title', 
            'description', 'diagnosis', 'treatment', 'record_date', 
            'created_at'
        ]
        read_only_fields = ['id', 'doctor', 'created_at', 'record_date']

class CreateAppointmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Appointment
        fields = ['doctor', 'date', 'reason']

    def validate(self, data):
        from .services import AppointmentValidationService
        
        doctor = data['doctor']
        date = data['date']
        
        # Validation 1: Date dans le futur
        is_valid_time, message = AppointmentValidationService.validate_appointment_retention(date)
        if not is_valid_time:
            raise serializers.ValidationError(message)

        # Validation 2: Disponibilité (chevauchement)
        if not AppointmentValidationService.is_slot_available(doctor, date):
            raise serializers.ValidationError("Ce créneau n'est pas disponible.")
            
        return data

    def create(self, validated_data):
        # Le patient est ajouté dans la vue via perform_create
        return super().create(validated_data)


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ['id', 'title', 'message', 'date', 'type']

class PatientDashboardSerializer(serializers.Serializer):
    user_info = serializers.SerializerMethodField()
    patient_profile = serializers.SerializerMethodField()
    next_appointment = serializers.SerializerMethodField()
    unread_messages_count = serializers.IntegerField(default=0) # Placeholder logic
    new_documents_count = serializers.SerializerMethodField()
    recent_notifications = serializers.SerializerMethodField()

    def get_user_info(self, obj):
        # obj is the user instance
        return {
            "first_name": obj.first_name,
            "last_name": obj.last_name,
            "email": obj.email,
            "phone": obj.phone
        }

    def get_patient_profile(self, obj):
        try:
            profile = obj.patientprofile
            return {
                "blood_type": profile.blood_type,
                "allergies": profile.allergies,
                "emergency_contact": profile.emergency_contact,
                "emergency_phone": profile.emergency_phone
            }
        except PatientProfile.DoesNotExist:
            return None

    def get_next_appointment(self, obj):
        try:
            profile = obj.patientprofile
            next_appt = Appointment.objects.filter(
                patient=profile, 
                date__gte=timezone.now(),
                status__in=['PENDING', 'CONFIRMED']
            ).order_by('date').first()
            if next_appt:
                return AppointmentSerializer(next_appt).data
            return None
        except PatientProfile.DoesNotExist:
            return None

    def get_new_documents_count(self, obj):
        try:
            profile = obj.patientprofile
            # Logic for "new" documents: e.g., created in the last 7 days and not seen (if we had a seen status)
            # For now, let's just count documents from the last 7 days
            week_ago = timezone.now() - timezone.timedelta(days=7)
            return MedicalDocument.objects.filter(patient=profile, created_at__gte=week_ago).count()
        except PatientProfile.DoesNotExist:
            return 0

    def get_recent_notifications(self, obj):
        notifications = Notification.objects.filter(user=obj).order_by('-date')[:5]
        return NotificationSerializer(notifications, many=True).data

# Serializers pour la messagerie
class MessageSerializer(serializers.ModelSerializer):
    sender_name = serializers.CharField(source='sender.get_full_name', read_only=True)
    sender_role = serializers.CharField(source='sender.role', read_only=True)
    file_url = serializers.SerializerMethodField()

    class Meta:
        model = Message
        fields = ['id', 'conversation', 'sender', 'sender_name', 'sender_role', 'content', 'file', 'file_url', 'is_read', 'sent_at', 'read_at']
        read_only_fields = ['id', 'sender', 'sent_at', 'read_at', 'file_url']

    def get_file_url(self, obj):
        if obj.file:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.file.url)
            return obj.file.url
        return None

class ConversationSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source='patient.get_full_name', read_only=True)
    doctor_name = serializers.CharField(source='doctor.get_full_name', read_only=True)
    last_message = serializers.SerializerMethodField()
    unread_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Conversation
        fields = ['id', 'patient', 'doctor', 'patient_name', 'doctor_name', 'created_at', 'last_message_at', 'last_message', 'unread_count']
        read_only_fields = ['id', 'patient', 'created_at', 'last_message_at']

    def get_last_message(self, obj):
        last_msg = obj.messages.order_by('-sent_at').first()
        if last_msg:
             return MessageSerializer(last_msg, context=self.context).data
        return None

    def get_unread_count(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            # Count messages where I am NOT the sender and is_read=False
            return obj.messages.exclude(sender=request.user).filter(is_read=False).count()
        return 0

