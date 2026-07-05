"""Category business logic."""
from apps.core.enums import CategoryType


# Default categories seeded for every new user
DEFAULT_INCOME_CATEGORIES = [
    ("Salary", "briefcase"),
    ("Rent Received", "home"),
    ("Business Income", "building"),
    ("Freelance", "laptop"),
    ("Interest Income", "percent"),
    ("Dividends", "trending-up"),
    ("Reimbursements", "receipt"),
    ("Gifts Received", "gift"),
    ("Refunds", "rotate-ccw"),
    ("Other Income", "plus-circle"),
]

DEFAULT_EXPENSE_CATEGORIES = [
    ("Groceries", "shopping-cart"),
    ("Rent", "home"),
    ("Utilities", "zap"),
    ("Subscriptions", "repeat"),
    ("Transport", "car"),
    ("Healthcare", "heart"),
    ("Insurance", "shield"),
    ("Education", "book-open"),
    ("Shopping", "shopping-bag"),
    ("Travel", "plane"),
    ("Entertainment", "film"),
    ("Dining Out", "utensils"),
    ("Taxes", "file-text"),
    ("Loan Repayment", "credit-card"),
    ("EMI Payment", "calendar"),
    ("Investment", "trending-up"),
    ("Charity", "heart"),
    ("Personal Care", "smile"),
    ("Household", "home"),
    ("Other Expenses", "plus-circle"),
]


class CategoryService:
    @staticmethod
    def seed_default_categories(user):
        """Create default income and expense categories for a new user."""
        from apps.categories.models import Category

        categories = []
        for i, (name, icon) in enumerate(DEFAULT_INCOME_CATEGORIES):
            categories.append(Category(
                user=user,
                name=name,
                category_type=CategoryType.INCOME,
                icon=icon,
                is_system=True,
                sort_order=i,
            ))
        for i, (name, icon) in enumerate(DEFAULT_EXPENSE_CATEGORIES):
            categories.append(Category(
                user=user,
                name=name,
                category_type=CategoryType.EXPENSE,
                icon=icon,
                is_system=True,
                sort_order=i,
            ))
        Category.objects.bulk_create(categories)

    @staticmethod
    def create_category(user, **validated_data):
        """Create a user-custom category."""
        from apps.categories.models import Category
        from apps.categories.emoji_mapper import suggest_emoji

        # Auto-assign emoji if icon is empty
        if not validated_data.get("icon"):
            name = validated_data.get("name", "")
            cat_type = validated_data.get("category_type", "expense")
            validated_data["icon"] = suggest_emoji(name, cat_type)

        return Category.objects.create(user=user, **validated_data)

    @staticmethod
    def get_category_tree(user, category_type=None):
        """Return categories for user, merging system defaults + user custom."""
        from apps.categories.models import Category

        qs = Category.objects.filter(
            models.Q(user=user) | models.Q(user__isnull=True, is_system=True)
        )
        if category_type:
            qs = qs.filter(category_type=category_type)
        return qs
