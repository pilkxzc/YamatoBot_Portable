"""
Список всіх callback handlers в боті
"""

print("=" * 60)
print("ADMIN PANEL CALLBACKS")
print("=" * 60)

admin_callbacks = [
    "admin_main",
    "admin_refresh_dashboard", 
    "admin_sync_databases",
    "admin_users_menu",
    "admin_users_list:X",
    "admin_user_details:X",
    "admin_grant_access",
    "admin_quick_grant:X",
    "admin_grant_days:X",
    "admin_grant_confirm",
    "admin_send_block",
    "admin_quick_block:X",
    "admin_block_send:X",
    "admin_search_user",
    "admin_stats_detailed",
    "admin_quick_reset:X",
    "admin_reset_confirm:X",
    "admin_noop",
    "admin_broadcast"
]

for cb in admin_callbacks:
    print(f"  ✓ {cb}")

print("\n" + "=" * 60)
print("YAMATOPAY BOT CALLBACKS")
print("=" * 60)

yamatopay_callbacks = [
    "personal_cabinet",
    "prolongation",
    "back_to_cabinet",
    "prolongation_X",  # де X - дні
    "pay_method:X",   # де X - метод (crypto/card)
    "confirm_payment",
    "check_payment_status"
]

for cb in yamatopay_callbacks:
    print(f"  ✓ {cb}")

print("\n" + "=" * 60)
print("✅ ВСЬОГО ХЕНДЛЕРІВ")
print("=" * 60)
print(f"  Admin: {len(admin_callbacks)}")
print(f"  YamatoPay: {len(yamatopay_callbacks)}")
print(f"  ВСЬОГО: {len(admin_callbacks) + len(yamatopay_callbacks)}")
print("=" * 60)
