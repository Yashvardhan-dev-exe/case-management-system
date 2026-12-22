from django.shortcuts import render, redirect, get_object_or_404
from .models import User
from .forms import LoginForm, EmployeeForm


# ---------------- LOGIN ----------------

def login(request):

    form = LoginForm()

    if request.method == "POST":

        username = request.POST.get("username")
        password = request.POST.get("password")

        try:
            user = User.objects.get(username=username, is_active=True)

            if user.check_password(password):

                request.session["user_id"] = user.id
                request.session["username"] = user.username
                request.session["name"] = user.full_name
                request.session["role"] = user.role

                return redirect("/dashboard/")

            else:

                return render(
                    request,
                    "accounts/login.html",
                    {
                        "form": form,
                        "error": "Invalid Password"
                    }
                )

        except User.DoesNotExist:

            return render(
                request,
                "accounts/login.html",
                {
                    "form": form,
                    "error": "User does not exist"
                }
            )

    return render(request, "accounts/login.html", {"form": form})


# ---------------- LOGOUT ----------------

def logout(request):

    request.session.flush()

    return redirect("/")


# ---------------- EMPLOYEE LIST ----------------

def employee_list(request):

    if request.session.get("role") != "Administrator":
        return redirect("/dashboard/")

    employees = User.objects.all()

    return render(
        request,
        "accounts/employee_list.html",
        {
            "employees": employees
        }
    )


# ---------------- ADD EMPLOYEE ----------------

def add_employee(request):

    if request.session.get("role") != "Administrator":
        return redirect("/dashboard/")

    form = EmployeeForm(request.POST or None)

    if form.is_valid():
        form.save()
        return redirect("/employees/")

    return render(
        request,
        "accounts/add_employee.html",
        {
            "form": form
        }
    )


# ---------------- EDIT EMPLOYEE ----------------

def edit_employee(request, pk):

    if request.session.get("role") != "Administrator":
        return redirect("/dashboard/")

    employee = get_object_or_404(User, id=pk)

    form = EmployeeForm(request.POST or None, instance=employee)

    if form.is_valid():
        form.save()
        return redirect("/employees/")

    return render(
        request,
        "accounts/edit_employee.html",
        {
            "form": form
        }
    )


# ---------------- DELETE EMPLOYEE ----------------

def delete_employee(request, pk):

    if request.session.get("role") != "Administrator":
        return redirect("/dashboard/")

    employee = get_object_or_404(User, id=pk)

    employee.delete()

    return redirect("/employees/")