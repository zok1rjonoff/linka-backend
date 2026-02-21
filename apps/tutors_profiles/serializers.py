from rest_framework import serializers

from .models import (
    Tutor,
    Specialty,
    TutorPricing,
    TutorAvailability,
    TutorTimeSlot,
)


class SpecialtySerializer(serializers.ModelSerializer):
    class Meta:
        model = Specialty
        fields = ["id", "key", "title"]


class TutorPricingSerializer(serializers.ModelSerializer):
    class Meta:
        model = TutorPricing
        fields = ["id", "currency", "minutes", "price"]


class TutorTimeSlotSerializer(serializers.ModelSerializer):
    class Meta:
        model = TutorTimeSlot
        fields = ["id", "start_time", "end_time"]


class TutorAvailabilitySerializer(serializers.ModelSerializer):
    slots = TutorTimeSlotSerializer(many=True, read_only=True)

    class Meta:
        model = TutorAvailability
        fields = ["id", "day_of_week", "slots"]


class TutorListSerializer(serializers.ModelSerializer):
    fullName = serializers.SerializerMethodField()
    displayName = serializers.SerializerMethodField()

    profilePhoto = serializers.SerializerMethodField()
    ieltsScore = serializers.DecimalField(source="ielts_score", max_digits=3, decimal_places=1)

    specialties = serializers.SlugRelatedField(slug_field="key", many=True, read_only=True)
    priceRange = serializers.SerializerMethodField()

    class Meta:
        model = Tutor
        fields = [
            "id",
            "fullName",
            "displayName",
            "profilePhoto",
            "ieltsScore",
            "experience",
            "gender",
            "specialties",
            "priceRange",
        ]

    def get_fullName(self, obj):
        # ✅ endi User’dan emas, Tutor’dan olamiz
        return f"{obj.first_name} {obj.last_name}".strip()

    def get_displayName(self, obj):
        return self.get_fullName(obj)

    def get_profilePhoto(self, obj):
        return obj.profile_photo.url if obj.profile_photo else None

    def get_priceRange(self, obj):
        qs = obj.pricing_items.all()
        if not qs.exists():
            return None

        currency = qs.first().currency
        prices = list(qs.values_list("price", flat=True))
        return {"min": min(prices), "max": max(prices), "currency": currency}


class TutorCreateSerializer(serializers.ModelSerializer):
    specialties = serializers.PrimaryKeyRelatedField(
        many=True, queryset=Specialty.objects.all(), required=False
    )

    class Meta:
        model = Tutor
        fields = [
            "id",
            "first_name",
            "last_name",
            "profile_photo",
            "intro_video",
            "bio",
            "ielts_score",
            "ielts_listening",
            "ielts_reading",
            "ielts_writing",
            "ielts_speaking",
            "experience",
            "gender",
            "specialties",
        ]

    def create(self, validated_data):
        specialties = validated_data.pop("specialties", [])
        tutor = Tutor.objects.create(**validated_data)
        if specialties:
            tutor.specialties.set(specialties)
        return tutor


class TutorDetailSerializer(serializers.ModelSerializer):
    fullName = serializers.SerializerMethodField()
    displayName = serializers.SerializerMethodField()

    profilePhoto = serializers.SerializerMethodField()
    introVideoUrl = serializers.SerializerMethodField()

    ieltsScore = serializers.DecimalField(source="ielts_score", max_digits=3, decimal_places=1)
    ieltsBreakdown = serializers.SerializerMethodField()

    specialties = serializers.SlugRelatedField(slug_field="key", many=True, read_only=True)

    pricing = serializers.SerializerMethodField()
    availability = serializers.SerializerMethodField()

    class Meta:
        model = Tutor
        fields = [
            "id",
            "fullName",
            "displayName",
            "profilePhoto",
            "introVideoUrl",
            "ieltsScore",
            "ieltsBreakdown",
            "bio",
            "experience",
            "gender",
            "specialties",
            "pricing",
            "availability",
        ]

    def get_fullName(self, obj):
        return f"{obj.first_name} {obj.last_name}".strip()

    def get_displayName(self, obj):
        return self.get_fullName(obj)

    def get_profilePhoto(self, obj):
        return obj.profile_photo.url if obj.profile_photo else None

    def get_introVideoUrl(self, obj):
        return obj.intro_video.url if obj.intro_video else None

    def get_ieltsBreakdown(self, obj):
        return {
            "listening": obj.ielts_listening,
            "reading": obj.ielts_reading,
            "writing": obj.ielts_writing,
            "speaking": obj.ielts_speaking,
        }

    def get_pricing(self, obj):
        qs = obj.pricing_items.all()
        if not qs.exists():
            return {"currency": "UZS", "durations": []}

        currency = qs.first().currency
        durations = [{"minutes": x.minutes, "price": x.price} for x in qs.order_by("minutes")]
        return {"currency": currency, "durations": durations}

    def get_availability(self, obj):
        rules = obj.availabilities.prefetch_related("slots").all()
        out = []
        for r in rules:
            out.append({
                "dayOfWeek": r.day_of_week,
                "slots": [s.start_time.strftime("%H:%M") for s in r.slots.all()],
            })
        return out


class TutorAvailabilityCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = TutorAvailability
        fields = ["id", "tutor", "day_of_week"]


class TutorTimeSlotCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = TutorTimeSlot
        fields = ["id", "availability", "start_time", "end_time"]