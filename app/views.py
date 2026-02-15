from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.views.generic import TemplateView
from django.contrib import messages
from .models import User, Booking, Package
from django.contrib.auth import get_user_model
import re



class HomePageView(TemplateView):
    template_name = 'client/home.html'


class AboutPageView(TemplateView):
    template_name = 'client/about.html'
    

class ServicesPageView(TemplateView):
    template_name = 'client/services.html'
    
    
class PackagePageView(TemplateView):
    template_name = 'client/package.html'


class GalleryPageView(TemplateView):
    template_name = 'client/gallery.html'
    
    
User = get_user_model()

def register(request):
    if request.method == 'POST':
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')
        phone = request.POST.get('phone')
        role = 'customer'

        errors = []

        # ✅ Required fields
        if not first_name:
            errors.append("First name is required.")
        if not last_name:
            errors.append("Last name is required.")
        if not username:
            errors.append("Username is required.")
        if not email:
            errors.append("Email is required.")
        if not password:
            errors.append("Password is required.")
        if not confirm_password:
            errors.append("Confirm password is required.")

        # ✅ Email unique
        if User.objects.filter(email=email).exists():
            errors.append("Email already exists.")

        # ✅ Username unique
        if User.objects.filter(username=username).exists():
            errors.append("Username already exists.")

        # ✅ Password match
        if password != confirm_password:
            errors.append("Passwords do not match.")

        # ✅ Password rules
        if len(password) < 8:
            errors.append("Password must be at least 8 characters.")
        if not re.search(r'[A-Z]', password):
            errors.append("Password must contain at least one uppercase letter.")
        if not re.search(r'[0-9]', password):
            errors.append("Password must contain at least one number.")
        # special character optional, no error

        # ❌ If may error, balik form
        if errors:
            return render(request, 'auth/register.html', {'errors': errors})

        # ✅ Create user
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name,
            phone_number=phone,
            role=role
        )

        return redirect('login')

    return render(request, 'auth/register.html')



User = get_user_model()

def user_login(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')

        # Try to get user by email
        try:
            user_obj = User.objects.get(email=email)
            username = user_obj.username  # Django authenticate needs username
        except User.DoesNotExist:
            return render(request, 'auth/login.html', {'error': 'Invalid email or password.'})

        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)

            if request.POST.get('remember_me'):
                request.session.set_expiry(1209600)  # 2 weeks
            else:
                request.session.set_expiry(0)  # browser close

            if user.role == 'customer':
                return redirect('home')
            elif user.role in ['admin', 'staff']:
                return redirect('dashboard')
        else:
            return render(request, 'auth/login.html', {'error': 'Invalid email or password.'})

    return render(request, 'auth/login.html')



def user_logout(request):
    logout(request)
    return redirect('home')


@login_required
def dashboard(request):
    if request.user.role not in ['admin', 'staff']:
        return HttpResponseForbidden("Not allowed")
    return render(request, 'admin/dashboard.html')


@login_required
def customer_profile(request):
    if request.user.role != 'customer':
        return HttpResponseForbidden("Not allowed")

    bookings = Booking.objects.filter(user=request.user).order_by('-created_at')

    return render(request, 'client/customer_profile.html', {'bookings': bookings})


@login_required
def admin_profile(request):
    if request.user.role not in ['admin', 'staff']:
        return HttpResponseForbidden("Not allowed")
    return render(request, 'admin/admin_profile.html')


# -------------------------
# CREATE BOOKING
# -------------------------
@login_required
def create_booking(request):
    if request.user.role != 'customer':
        return HttpResponseForbidden("Not allowed")

    if request.method == "POST":
        Booking.objects.create(
            user=request.user,
            event_type=request.POST.get('event_type'),
            event_date=request.POST.get('event_date'),
            event_time=request.POST.get('event_time'),
            event_location=request.POST.get('event_location'),
            number_of_guests=request.POST.get('number_of_guests'),
            package_type=request.POST.get('package_type'),
            special_requests=request.POST.get('special_requests'),
            total_price=request.POST.get('total_price')
        )

        messages.success(request, "Booking created successfully!")
        return redirect('customer_profile')

    return render(request, 'client/booking/booking_form.html')


# -------------------------
# VIEW BOOKING
# -------------------------
@login_required
def view_booking(request, id):
    booking = get_object_or_404(Booking, id=id)

    if request.user != booking.user:
        return HttpResponseForbidden("Not allowed")

    return render(request, 'client/booking/booking_detail.html', {'booking': booking})


# -------------------------
# EDIT BOOKING
# -------------------------
@login_required
def edit_booking(request, id):
    booking = get_object_or_404(Booking, id=id)

    if request.user != booking.user:
        return HttpResponseForbidden("Not allowed")

    # ❌ Dapat pwede mag-edit ONLY kapag:
    # 1) pending OR
    # 2) edit_allowed = True
    if not (booking.status == 'pending' or booking.edit_allowed):
        messages.error(request, "You cannot edit this booking.")
        return redirect('customer_profile')

    if request.method == "POST":
        booking.event_type = request.POST.get('event_type')
        booking.event_date = request.POST.get('event_date')
        booking.event_time = request.POST.get('event_time')
        booking.event_location = request.POST.get('event_location')
        booking.number_of_guests = request.POST.get('number_of_guests')
        booking.package_type = request.POST.get('package_type')
        booking.special_requests = request.POST.get('special_requests')
        booking.total_price = request.POST.get('total_price')

        booking.edit_allowed = False  # ❗ after editing, turn off
        booking.save()

        messages.success(request, "Booking updated successfully!")
        return redirect('customer_profile')

    return render(request, 'client/booking/booking_form.html', {'booking': booking})


# -------------------------
# DELETE BOOKING
# -------------------------
@login_required
def delete_booking(request, id):
    booking = get_object_or_404(Booking, id=id)

    if request.user != booking.user:
        return HttpResponseForbidden("Not allowed")

    if booking.status != 'pending':
        messages.error(request, "Only pending bookings can be deleted.")
        return redirect('customer_profile')

    if request.method == "POST":
        booking.delete()
        messages.success(request, "Booking deleted successfully!")
        return redirect('customer_profile')

    return render(request, 'client/booking/booking_delete_confirm.html', {'booking': booking})


# -------------------------
# ADMIN APPROVE/DENY BOOKING
# -------------------------
@login_required
def admin_booking_list(request):
    if request.user.role not in ['admin', 'staff']:
        return HttpResponseForbidden("Not allowed")

    bookings = Booking.objects.order_by('-created_at')
    return render(request, 'admin/booking/admin_booking_list.html', {'bookings': bookings})

@login_required
def admin_booking_detail(request, id):
    if request.user.role not in ['admin', 'staff']:
        return HttpResponseForbidden("Not allowed")

    booking = get_object_or_404(Booking, id=id)

    return render(request, 'admin/booking/admin_booking_detail.html', {
        'booking': booking,
    })


@login_required
def admin_booking_action(request, id, action):
    if request.user.role not in ['admin', 'staff']:
        return HttpResponseForbidden("Not allowed")

    booking = get_object_or_404(Booking, id=id)

    if action == 'confirm':
        booking.status = 'confirmed'
        booking.save()
        messages.success(request, "Booking confirmed!")
    elif action == 'deny':
        booking.status = 'cancelled'
        booking.save()
        messages.success(request, "Booking denied!")

    return redirect('admin_booking_list')


@login_required
def request_cancel_booking(request, id):
    booking = get_object_or_404(Booking, id=id, user=request.user)

    if booking.status not in ['pending', 'confirmed']:
        messages.error(request, "You cannot cancel this booking.")
        return redirect('customer_profile')

    booking.status = 'cancel_requested'
    booking.save()

    messages.success(request, "Cancel request sent. Please wait for admin approval.")
    return redirect('customer_profile')



@login_required
def admin_cancel_action(request, id, action):
    if request.user.role not in ['admin', 'staff']:
        return HttpResponseForbidden("Not allowed")

    booking = get_object_or_404(Booking, id=id)

    if booking.status != 'cancel_requested':
        messages.error(request, "Invalid action.")
        return redirect('admin_booking_list')

    if action == 'approve':
        booking.status = 'cancelled'
        messages.success(request, "Cancel approved.")
    elif action == 'deny':
        booking.status = 'confirmed'
        messages.success(request, "Cancel denied.")

    booking.save()
    return redirect('admin_booking_list')


@login_required
def request_edit_booking(request, id):
    booking = get_object_or_404(Booking, id=id, user=request.user)

    if booking.status != 'confirmed':
        messages.error(request, "Only confirmed bookings can request edit.")
        return redirect('customer_profile')

    booking.edit_requested = True
    booking.save()
    messages.success(request, "Edit request sent.")
    return redirect('customer_profile')


@login_required
def admin_edit_action(request, id, action):
    if request.user.role not in ['admin', 'staff']:
        return HttpResponseForbidden("Not allowed")

    booking = get_object_or_404(Booking, id=id)

    if not booking.edit_requested:
        messages.error(request, "No edit request found.")
        return redirect('admin_booking_list')

    if action == 'approve':
        booking.edit_requested = False
        booking.edit_allowed = True
        messages.success(request, "Edit approved. You can now edit the booking.")
    elif action == 'deny':
        booking.edit_requested = False
        booking.edit_allowed = False
        messages.success(request, "Edit denied.")

    booking.save()
    return redirect('admin_booking_list')




# =========================
# ADMIN USER MANAGEMENT
# =========================

@login_required
def admin_user_list(request):
    if request.user.role not in ['admin', 'staff']:
        return HttpResponseForbidden("Not allowed")

    users = User.objects.all().order_by('username')
    return render(request, 'admin/user/admin_user_list.html', {'users': users})


@login_required
def admin_user_edit(request, id):
    if request.user.role != 'admin':
        return HttpResponseForbidden("Admins only")

    user_obj = get_object_or_404(User, id=id)

    # ❌ bawal i-edit ang sarili
    if user_obj == request.user:
        messages.error(request, "You cannot edit your own account.")
        return redirect('admin_user_list')

    if request.method == 'POST':
        user_obj.first_name = request.POST.get('first_name')
        user_obj.last_name = request.POST.get('last_name')
        user_obj.email = request.POST.get('email')
        user_obj.phone_number = request.POST.get('phone_number')
        user_obj.role = request.POST.get('role')

        user_obj.save()
        messages.success(request, "User updated successfully.")
        return redirect('admin_user_list')

    return render(request, 'admin/user/admin_user_edit.html', {'u': user_obj})


@login_required
def admin_user_toggle_active(request, id):
    if request.user.role != 'admin':
        return HttpResponseForbidden("Admins only")

    user_obj = get_object_or_404(User, id=id)

    if user_obj == request.user:
        messages.error(request, "You cannot deactivate yourself.")
        return redirect('admin_user_list')

    user_obj.is_active = not user_obj.is_active
    user_obj.save()

    status = "activated" if user_obj.is_active else "deactivated"
    messages.success(request, f"User {status}.")
    return redirect('admin_user_list')


@login_required
def admin_user_delete(request, id):
    if request.user.role != 'admin':
        return HttpResponseForbidden("Admins only")

    user_obj = get_object_or_404(User, id=id)

    if user_obj == request.user:
        messages.error(request, "You cannot delete yourself.")
        return redirect('admin_user_list')

    user_obj.delete()
    messages.success(request, "User deleted.")
    return redirect('admin_user_list')



@login_required
def admin_package_create(request):
    if request.user.role not in ['admin', 'staff']:
        return HttpResponseForbidden("Not allowed")

    if request.method == "POST":
        Package.objects.create(
            name=request.POST.get('name'),
            image=request.FILES.get('image'),
            features=request.POST.get('features'),
            price=request.POST.get('price'),
            service_charge=request.POST.get('service_charge'),
            notes=request.POST.get('notes'),
            service_features=request.POST.get('service_features'),
            service_notes=request.POST.get('service_notes'),
            is_featured=True if request.POST.get('is_featured') else False,
        )

        messages.success(request, "Package created successfully!")
        return redirect('admin_package_list')

    return render(request, 'admin/package/package_form.html')



@login_required
def admin_package_edit(request, id):
    if request.user.role not in ['admin', 'staff']:
        return HttpResponseForbidden("Not allowed")

    package = get_object_or_404(Package, id=id)

    if request.method == "POST":
        package.name = request.POST.get('name')
        package.features = request.POST.get('features')
        package.price = request.POST.get('price')
        package.notes = request.POST.get('notes')
        package.service_charge = request.POST.get('service_charge')
        package.service_features = request.POST.get('service_features')
        package.service_notes = request.POST.get('service_notes')
        package.is_featured = True if request.POST.get('is_featured') else False


        if request.FILES.get('image'):
            package.image = request.FILES.get('image')

        package.save()
        messages.success(request, "Package updated successfully!")
        return redirect('admin_package_list')

    return render(request, 'admin/package/package_form.html', {'package': package})



@login_required
def admin_package_list(request):
    if request.user.role not in ['admin', 'staff']:
        return HttpResponseForbidden("Not allowed")

    # Featured packages first, then others, newest first
    packages = Package.objects.all().order_by('-is_featured', '-created_at')
    return render(request, 'admin/package/package_list.html', {'packages': packages})



@login_required
def admin_package_delete(request, id):
    if request.user.role not in ['admin', 'staff']:
        return HttpResponseForbidden("Not allowed")

    package = get_object_or_404(Package, id=id)
    package.delete()
    messages.success(request, "Package deleted successfully!")
    return redirect('admin_package_list')


def package(request):
    # Featured packages first
    packages = Package.objects.all().order_by('-is_featured', '-created_at')
    return render(request, 'client/package.html', {'packages': packages})
