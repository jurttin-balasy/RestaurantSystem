from . import models
from rest_framework.serializers import (
    ModelSerializer, DecimalField, 
    ValidationError, TimeField, ReadOnlyField,
    CharField, SerializerMethodField, PrimaryKeyRelatedField
)

from USErs.models import RestoranAdminmodel
from django.db import transaction


class AdminMiniSerializer(ModelSerializer):
    phone_number = ReadOnlyField(source='user.phone_number')
    first_name = ReadOnlyField(source='user.first_name')
    last_name = ReadOnlyField(source='user.last_name')

    class Meta:
        model = RestoranAdminmodel
        fields = ('id', 'phone_number', 'first_name', 'last_name')


class RestaurantListSerializer(ModelSerializer):
    start_time = TimeField(
            format='%H:%M',
            input_formats=['%H:%M', '%H-%M']
        )

    end_time = TimeField(
        format='%H:%M',
        input_formats=['%H:%M', '%H-%M']
    )


    admin = SerializerMethodField(read_only=True)

    class Meta:
        model = models.Restaurant
        fields = ('id', 'name', 'address', 'phone', 'is_active', 'start_time', 'end_time', 'admin')

    def get_admin(self, obj):
        admin = RestoranAdminmodel.objects.filter(restaurant=obj).first()
        if not admin:
            return None

        serializer = AdminMiniSerializer(admin)
        return serializer.data






class RestaurantCustomerListSerializer(ModelSerializer):
    start_time = TimeField(
            format='%H:%M',
            input_formats=['%H:%M', '%H-%M']
        )

    end_time = TimeField(
        format='%H:%M',
        input_formats=['%H:%M', '%H-%M']
    )



    class Meta:
        model = models.Restaurant
        fields = ('id', 'name', 'address', 'phone', 'is_active', 'start_time', 'end_time')

        

class CategoryListSerializer(ModelSerializer):
    class Meta:
        model = models.Category
        fields = ('id', 'restaurant', 'name', 'order_index')
        read_only_fields = ('restaurant',)
        

class CategoryEditSerializer(ModelSerializer):
    class Meta:
        model = models.Category
        fields = ('id', 'restaurant', 'name', 'order_index')
        read_only_fields = ('restaurant', )
        

class ReceptItemNestedCreateSerializer(ModelSerializer):
    ingredient = PrimaryKeyRelatedField(queryset = models.Ingredient.objects.all() , required=True, allow_null=False)

    class Meta:
        model = models.ReceptItem
        fields = ('ingredient', 'quantity_per_serving', 'unit')



class DishCreateSerializer(ModelSerializer):
    recipe_items = ReceptItemNestedCreateSerializer(many=True, required=False)


    class Meta:
        model = models.Dish
        fields = ('id', 'category', 'name', 'is_available', 'price', 'description', 'recipe_items')
        read_only_fields = ('category', 'is_available')




    def validate_recipe_items(self, items):
        seen_ingredients = set()
        for item in items:
            ingredient = item['ingredient']
            if ingredient.id in seen_ingredients:
                raise ValidationError(
                    f"'{ingredient.name}' ingredientin bir taom retseptine eki márte qosıp bolmaydı."
                )

            seen_ingredients.add(ingredient.id)

        return items

    
    def validate(self, attrs):
        category = self.context.get('category')
        items = attrs.get('recipe_items', [])

        if category and items:
            for item in items:
                ingredient = item['ingredient']
                if ingredient.restaurant_id != category.restaurant_id:
                    raise ValidationError({
                        "recipe_items": f"'{ingredient.name}' ushbu restoran omboriga tegishli emas!"
                    })
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        recipe_items_data = validated_data.pop('recipe_items', [])
        dish = models.Dish.objects.create(**validated_data)

        if recipe_items_data:
            models.ReceptItem.objects.bulk_create([
                models.ReceptItem(dish=dish, **item_data)
                for item_data in recipe_items_data
            ])

        return dish

class DishListSerializer(ModelSerializer):
    class Meta:
        model = models.Dish
        fields = ('id', 'category', 'name', 'price', 'is_available', 'description', 'recipe_items')
        read_only_fields = ('category', 'recipe_items')

class DishUpdateSerializer(ModelSerializer):
    recipe_items = ReceptItemNestedCreateSerializer(many=True, required=False)


    class Meta:
        model = models.Dish
        fields = ('name', 'price', 'description', 'is_available', 'recipe_items')

    def validate_recipe_items(self, items):
        seen_ingredients = set()
        for item in items:
            ingredient = item['ingredient']
            if ingredient.id in seen_ingredients:
                raise ValidationError(
                    f"'{ingredient.name}' ingredientini bitta taom retseptiga ikki marta kiritib bo'lmaydi."
                )
            seen_ingredients.add(ingredient.id)
        return items

    def validate(self, attrs):
        items = attrs.get('recipe_items')
        if items is not None and self.instance:
            restaurant_id = self.instance.category.restaurant_id
            for item in items:
                ingredient = item['ingredient']
                if ingredient.restaurant_id != restaurant_id:
                    raise ValidationError({
                        "recipe_items": f"'{ingredient.name}' ushbu restoran omboriga tegishli emas!"
                    })
        return attrs

    @transaction.atomic
    def update(self, instance, validated_data):
        recipe_items_data = validated_data.pop('recipe_items', None)

        instance = super().update(instance, validated_data)

        if recipe_items_data is not None:
            keep_ingredient_ids = []
            for item_data in recipe_items_data:
                ingredient = item_data['ingredient']
                keep_ingredient_ids.append(ingredient.id)
                models.ReceptItem.objects.update_or_create(
                    dish=instance,
                    ingredient=ingredient,
                    defaults={
                        'quantity_per_serving': item_data['quantity_per_serving'],
                        'unit': item_data.get('unit', 'none'),
                    }
                )

            # Ro'yxatda yuborilmagan (olib tashlangan) eski ingredientlarni o'chirish
            instance.recipe_items.exclude(ingredient_id__in=keep_ingredient_ids).delete()

        return instance

class DishDetailSerializer(ModelSerializer):
    # recipe_items = ReceptItemNestedCreateSerializer(many=True)

    class Meta:
        model = models.Dish
        fields = ('id', 'category', 'name', 'price', 'is_available', 'description', 'recipe_items')
        read_only_fields = ('category', 'recipe_items')


class DishStopResponseSerializer(ModelSerializer):
    class Meta:
        model = models.Dish
        fields = ('id', 'category', 'name', 'price', 'is_available', 'description', 'recipe_items')

class DishStoplistSerializer(ModelSerializer):
    class Meta:
        model = models.Dish
        fields = ('category', 'name', 'is_available')
        read_only_fields = ('category', 'name')
        


class TableListSerializer(ModelSerializer):
    class Meta:
        model = models.Table
        fields = ('id', 'restaurant', 'number', 'seats', 'status')
        read_only_fields = ('restaurant', )
    

class TableBookSerializer(ModelSerializer):
    class Meta:
        model = models.Table
        fields = ('restaurant', 'number', 'guess_count', 'status')
        read_only_fields = ('restaurant', 'guess_count', 'number')



class ReceptItemSerializer(ModelSerializer):
    class Meta:
        model = models.ReceptItem
        fields = ('id', 'dish', 'ingredient', 'quantity_per_serving', 'unit')
        read_only_fields = ('dish', )


class IngredientSerializer(ModelSerializer):
    class Meta:
        model = models.Ingredient
        fields = ('restaurant', 'id', 'name', 'current_stock', 'unit', 'min_stock')
        read_only_fields = ('restaurant',)


class IngredientDetailSerializer(ModelSerializer):

    class Meta:
        model = models.Ingredient
        fields = ('restaurant', 'id', 'name', 'current_stock', 'unit', 'min_stock')
        read_only_fields = ('restaurant', 'name', 'current_stock')


class IngredientPartialpdateSerializer(ModelSerializer):
    class Meta:
        model = models.Ingredient
        fields = ('id', "restaurant", "name", 'current_stock', 'unit', 'min_stock')
        read_only_fields = ('id', 'restaurant', 'current_stock')


class IngredientAddSerializer(ModelSerializer):
    quantity = DecimalField(max_digits=10, decimal_places=2, required=True, write_only=True)

    class Meta:
        model = models.Ingredient
        fields = ('quantity',)
        read_only_fields = ('name', 'current_stock','unit')

    def validate_quantity(self, value):
        if value <= 0:
            raise ValidationError("Mugdar 0 den kishi bolmawi kerek!")
        return value


class IngredientSubtractSerializer(ModelSerializer):
    quantity = DecimalField(max_digits=10, decimal_places=2, required=True, write_only=True)
    reason = CharField(required=True, write_only=True)

    class Meta:
        model = models.Ingredient
        fields = ('quantity', 'reason')

    def validate_quantity(self, value):
        if value <=0:
            raise ValidationError("Mugdar 0 den kishi bolmawi kerek!")
        elif self.instance and value > self.instance.current_stock:
            raise ValidationError("Skladta barinan artiq bolip ketti!")

        return value

        

class StockTransationSerializer(ModelSerializer):
    class Meta:
        model = models.StockTransaction
        fields = '__all__'




class MenuSerializer(ModelSerializer):
    dishes = DishListSerializer(read_only=True, many=True)
    class Meta:
        model = models.Category
        fields = ('id', 'restaurant', 'name', 'order_index', 'dishes')