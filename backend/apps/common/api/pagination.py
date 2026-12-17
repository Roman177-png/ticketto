from rest_framework import serializers


def paginated_response_serializer(
    item_serializer: type[serializers.BaseSerializer],
) -> type[serializers.Serializer]:
    return type(
        f"Paginated{item_serializer.__name__}",
        (serializers.Serializer,),
        {
            "count": serializers.IntegerField(),
            "next": serializers.CharField(allow_null=True),
            "previous": serializers.CharField(allow_null=True),
            "results": item_serializer(many=True),
        },
    )
