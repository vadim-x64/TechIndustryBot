async def delete_previous_message(context):
    previous_message = context.user_data.get("previous_message")
    if previous_message:
        try:
            await previous_message.delete()
        except Exception as e:
            print(f"Error deleting message: {e}")
        finally:
            context.user_data["previous_message"] = None
