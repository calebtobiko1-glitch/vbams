from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.http import JsonResponse
from django.db.models import Q
from django.utils import timezone
import random, string
from .models import Driver, Booking, DriverResponse

def generate_booking_number():
    return 'BK' + ''.join(random.choices(string.digits, k=8))

# ─── PUBLIC ───────────────────────────────────────────────
def home(request):
    if request.method == 'POST':
        booking = Booking.objects.create(
            booking_number=generate_booking_number(),
            user_name=request.POST['user_name'],
            mobile=request.POST['mobile'],
            email=request.POST.get('email', ''),
            vehicle_type=request.POST['vehicle_type'],
            vehicle_number=request.POST['vehicle_number'],
            location=request.POST['location'],
            problem_description=request.POST['problem_description'],
        )
        return render(request, 'user/success.html', {'booking': booking})
    return render(request, 'user/home.html')

# ─── AUTH ─────────────────────────────────────────────────
def login_view(request):
    if request.user.is_authenticated:
        return redirect_by_role(request.user)
    if request.method == 'POST':
        user = authenticate(request, username=request.POST['username'], password=request.POST['password'])
        if user:
            login(request, user)
            return redirect_by_role(user)
        messages.error(request, 'Invalid username or password.')
    return render(request, 'shared/login.html')

def redirect_by_role(user):
    if user.is_superuser:
        return redirect('admin_dashboard')
    try:
        user.driver
        return redirect('driver_dashboard')
    except:
        return redirect('home')

def logout_view(request):
    logout(request)
    return redirect('login')

# ─── ADMIN ────────────────────────────────────────────────
@login_required
def admin_dashboard(request):
    if not request.user.is_superuser:
        return redirect('home')
    bookings = Booking.objects.all()
    ctx = {
        'total_drivers': Driver.objects.count(),
        'total_new': bookings.filter(status='pending').count(),
        'total_approved': bookings.filter(status='approved').count(),
        'total_rejected': bookings.filter(status='rejected').count(),
        'total_on_the_way': bookings.filter(status='on_the_way').count(),
        'total_completed': bookings.filter(status='completed').count(),
    }
    return render(request, 'admin/dashboard.html', ctx)

@login_required
def admin_drivers(request):
    if not request.user.is_superuser:
        return redirect('home')
    drivers = Driver.objects.select_related('user').all()
    return render(request, 'admin/drivers.html', {'drivers': drivers})

@login_required
def admin_add_driver(request):
    if not request.user.is_superuser:
        return redirect('home')
    if request.method == 'POST':
        username = request.POST['username']
        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists.')
        else:
            user = User.objects.create_user(
                username=username,
                password=request.POST['password'],
                first_name=request.POST['first_name'],
                last_name=request.POST['last_name'],
                email=request.POST.get('email', '')
            )
            Driver.objects.create(user=user, mobile=request.POST['mobile'], address=request.POST.get('address',''))
            messages.success(request, 'Driver added successfully.')
            return redirect('admin_drivers')
    return render(request, 'admin/add_driver.html')

@login_required
def admin_delete_driver(request, driver_id):
    if not request.user.is_superuser:
        return redirect('home')
    driver = get_object_or_404(Driver, id=driver_id)
    driver.user.delete()
    messages.success(request, 'Driver deleted.')
    return redirect('admin_drivers')

@login_required
def admin_bookings(request):
    if not request.user.is_superuser:
        return redirect('home')
    bookings = Booking.objects.all().order_by('-created_at')
    return render(request, 'admin/bookings.html', {'bookings': bookings})

@login_required
def admin_booking_detail(request, booking_id):
    if not request.user.is_superuser:
        return redirect('home')
    booking = get_object_or_404(Booking, id=booking_id)
    drivers = Driver.objects.filter(is_active=True)
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'approve':
            booking.status = 'approved'
            booking.admin_remarks = request.POST.get('remarks', '')
        elif action == 'reject':
            booking.status = 'rejected'
            booking.admin_remarks = request.POST.get('remarks', '')
        elif action == 'assign':
            driver_id = request.POST.get('driver_id')
            booking.driver = get_object_or_404(Driver, id=driver_id)
            booking.status = 'assigned'
        booking.save()
        messages.success(request, 'Booking updated.')
        return redirect('admin_bookings')
    return render(request, 'admin/booking_detail.html', {'booking': booking, 'drivers': drivers})

@login_required
def admin_search(request):
    if not request.user.is_superuser:
        return redirect('home')
    query = request.GET.get('q', '')
    bookings = Booking.objects.filter(
        Q(booking_number__icontains=query) |
        Q(user_name__icontains=query) |
        Q(mobile__icontains=query)
    ) if query else Booking.objects.none()
    return render(request, 'admin/search.html', {'bookings': bookings, 'query': query})

@login_required
def admin_reports(request):
    if not request.user.is_superuser:
        return redirect('home')
    bookings = Booking.objects.none()
    from_date = request.GET.get('from_date')
    to_date = request.GET.get('to_date')
    driver_id = request.GET.get('driver_id')
    if from_date and to_date:
        bookings = Booking.objects.filter(created_at__date__gte=from_date, created_at__date__lte=to_date)
        if driver_id:
            bookings = bookings.filter(driver_id=driver_id)
    drivers = Driver.objects.all()
    return render(request, 'admin/reports.html', {'bookings': bookings, 'drivers': drivers})

@login_required
def admin_driver_responses(request):
    if not request.user.is_superuser:
        return redirect('home')
    responses = DriverResponse.objects.select_related('booking','driver').order_by('-created_at')
    return render(request, 'admin/driver_responses.html', {'responses': responses})

# ─── DRIVER ───────────────────────────────────────────────
def get_driver(user):
    try:
        return user.driver
    except:
        return None

@login_required
def driver_dashboard(request):
    driver = get_driver(request.user)
    if not driver:
        return redirect('home')
    bookings = Booking.objects.filter(driver=driver)
    ctx = {
        'total_new': bookings.filter(status='assigned').count(),
        'total_inprocess': bookings.filter(status='on_the_way').count(),
        'total_completed': bookings.filter(status='completed').count(),
    }
    return render(request, 'driver/dashboard.html', ctx)

@login_required
def driver_bookings(request):
    driver = get_driver(request.user)
    if not driver:
        return redirect('home')
    bookings = Booking.objects.filter(driver=driver).order_by('-created_at')
    return render(request, 'driver/bookings.html', {'bookings': bookings})

@login_required
def driver_update_booking(request, booking_id):
    driver = get_driver(request.user)
    if not driver:
        return redirect('home')
    booking = get_object_or_404(Booking, id=booking_id, driver=driver)
    if request.method == 'POST':
        new_status = request.POST.get('status')
        remarks = request.POST.get('remarks', '')
        booking.status = new_status
        booking.save()
        DriverResponse.objects.create(booking=booking, driver=driver, remarks=remarks, status_update=new_status)
        messages.success(request, 'Status updated.')
        return redirect('driver_bookings')
    return render(request, 'driver/update_booking.html', {'booking': booking})

@login_required
def driver_search(request):
    driver = get_driver(request.user)
    if not driver:
        return redirect('home')
    query = request.GET.get('q', '')
    bookings = Booking.objects.filter(driver=driver).filter(
        Q(booking_number__icontains=query) |
        Q(user_name__icontains=query) |
        Q(mobile__icontains=query)
    ) if query else Booking.objects.none()
    return render(request, 'driver/search.html', {'bookings': bookings, 'query': query})

@login_required
def driver_reports(request):
    driver = get_driver(request.user)
    if not driver:
        return redirect('home')
    bookings = Booking.objects.filter(driver=driver)
    ctx = {
        'total_assigned': bookings.count(),
        'total_completed': bookings.filter(status='completed').count(),
        'total_pending': bookings.exclude(status='completed').count(),
        'bookings': bookings.order_by('-created_at'),
    }
    return render(request, 'driver/reports.html', ctx)

@login_required
def update_profile(request):
    if request.method == 'POST':
        user = request.user
        user.first_name = request.POST.get('first_name', user.first_name)
        user.last_name = request.POST.get('last_name', user.last_name)
        user.email = request.POST.get('email', user.email)
        user.save()
        driver = get_driver(user)
        if driver:
            driver.mobile = request.POST.get('mobile', driver.mobile)
            driver.address = request.POST.get('address', driver.address)
            driver.save()
        messages.success(request, 'Profile updated.')
        return redirect_by_role(user)
    return render(request, 'shared/profile.html')

@login_required
def change_password(request):
    if request.method == 'POST':
        user = request.user
        if user.check_password(request.POST['old_password']):
            user.set_password(request.POST['new_password'])
            user.save()
            messages.success(request, 'Password changed. Please log in again.')
            return redirect('login')
        messages.error(request, 'Old password is incorrect.')
    return render(request, 'shared/change_password.html')
