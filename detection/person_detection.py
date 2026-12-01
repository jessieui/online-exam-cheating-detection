def analyze_objects(objects):

    result = {

        "phone": False,

        "laptop": False,

        "extra_laptop": False,

        "person": False

    }


    laptop_count = 0


    for item in objects:

        name = item["object"]


        if name == "cell phone":

            result["phone"] = True


        elif name == "laptop":

            laptop_count += 1


        elif name == "person":

            result["person"] = True


    if laptop_count >= 1:

        result["laptop"] = True


    if laptop_count >= 2:

        result["extra_laptop"] = True


    return result