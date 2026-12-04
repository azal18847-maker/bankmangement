import json
import random
import string
class Bank:
    database ="data.json"
    data=[] #dummy data
    with open("data.json","r") as fs:
        data=json.loads(fs.read())
    
    
    
    @classmethod
    def __update(cls):
        with open("data.json","w") as fs:
            fs.write(json.dumps(cls.data))
    
    
    
    @classmethod
    def __generate_account(cls):
        digit=random.choices(string.digits,k=3)
        alpha=random.choices(string.ascii_letters,k=2)
        special=random.choices("!@#$%^&*()",k=1)
        all=digit+alpha+special
        random.shuffle(all)
        return "".join(all)
    def CreateAccount(self):#instance method
        info={
            "name" : input("Enter your name: "),
            "age": int(input("Enter your age: ")),
            "Phone": int(input("Enter your comtact no. : ")),
            "email": input("Enter your email id: "),
            "Pin" : int(input("Enter your pin:" )),
            "accountNo." : Bank.__generate_account(),
            "balance" : 0
        }
        if info["age"] <18 :
            print("Bank account can_not be created...")
            print("!!! AGE MUST BE GREATER THEN EQUALS TO 18 !!!")
        elif len(str(info["Pin"])) !=4:
            print("Bank account can_not be created...")
            print("!!! PIN SHOULD BE EQUALS TO FOUR DIGITS XXXX !!!")
        elif len(info["phone"]) != 10:
            print("Bank account can_not be created...")
            print("!!! MOBILE NUMBER MUST BE XXXXXXXXXX 10 DIGITS !!!")
        else:
            print("...Bank account has been created successfully...")
            for keys,values in(info.items()):
                print(keys ,":",values)
            Bank.data.append(info)
            Bank.__update()
    def depositM(self):
        accountNo = input("Enter your account No.")
        Pin =int(input("Enter a Pin "))
        user =[i for i in Bank.data if i["accountNo."] == accountNo and i["Pin"] == Pin]
        if user == False:
            print("User does not exists !!!")
        else:
            amount = int(input("How much do you want to  deposit in your account: "))
            if (amount >1000000 or amount<0):
                print("sorry the amount is too much ")
            else:
                user[0]['balance'] +=amount
                Bank.__update()
                print("Amount deposited successfully!!!...")
    def WithdrawelM(self):
        accountNo = input("Enter your account No.")
        Pin =int(input("Enter a Pin "))
        user =[i for i in Bank.data if i["accountNo."] == accountNo and i["Pin"] == Pin]
        if user == False:
            print("User does not exists !!!")
        else:
            amount = int(input("How much do you want to  withdraw in your account: "))
            if user[0]["balance"]< amount:
                print("Insufficent Balance ")
            else:
                user[0]['balance'] -=amount
                Bank.__update()
                print("Amount Withdrawal successfully!!!...")
    def ShowDetails(self):
        accountNo = input("Enter your account No.")
        Pin =int(input("Enter a Pin "))
        user =[i for i in Bank.data if i["accountNo."] == accountNo and i["Pin"] == Pin]
        if user == False:
            print("User does not exists !!!")
        else:
            for keys,values in user[0].items():
                print(f"{keys} : {values}")
    def updatedetails(self):
        accountNo = input("Enter your account No.")
        Pin =int(input("Enter a Pin "))
        user =[i for i in Bank.data if i["accountNo."] == accountNo and i["Pin"] == Pin]
        if user == False:
            print("User does not exists !!!")
        else:
                print("NOTE : You can not Change your account No. and Balance of your account. ")
                print("NOTE : Fill the valid details for changing or leave blank for no change.")
                new_info ={
                    "name" : input("Enter your name: "),
                    "age": input("Enter your age: "),
                    "Phone": input("Enter your comtact no. : "),
                    "email": input("Enter your email id: "),
                    "Pin" : input("Enter your pin:" )
                }
                if new_info["name"] == "":
                    new_info["name"] =user[0]["name"]
                if new_info["age"] == "":
                    new_info["age"] =user[0]["age"]
                if new_info["email"] == "":
                    new_info["email"] =user[0]["email"]
                if new_info["Phone"] == "":
                    new_info["Phone"] =user[0]["Phone"]
                if new_info["Pin"] == "":
                    new_info["Pin"] =user[0]["Pin"]
                new_info["accountNo."] =user[0]["accountNo."]
                new_info["balance"] =user[0]["balance"]
                if type(new_info["age"]) == str:
                    new_info["age"] =int(new_info["age"])
                
                if type(new_info["Phone"]) == str:
                    new_info["Phone"] =int(new_info["Phone"])
                if type(new_info["Pin"]) == str:
                    new_info["Pin"] =int(new_info["Pin"])
                for i in new_info:
                    if new_info[i] == user[0][i]:
                        continue
                    else:
                        user[0][i] = new_info[i]
                Bank.__update()
                print("Details Updated successfully!!!...")
                              
                
    def deleteuser(self):
        accountNo = input("Enter your account No.")
        Pin =int(input("Enter a Pin "))
        user =[i for i in Bank.data if i["accountNo."] == accountNo and i["Pin"] == Pin]
        if user == False:
            print("User does not exists !!!")
        else:
            check =input("do you really want to delete your account(Y/N)")
            if check =="Y" or check == "y":
                Bank.data.remove(user[0])
                Bank.__update()
                print("User Deleted successfully!!!..")
            else:
                print("Bypassed")

print("Press 1 for Creating a new Bank account")
print("Press 2 for Deposting amount in your account")
print("Press 3 for Withdrawing amount in your account")
print("Press 4 for show the details")
print("Press 5 for Updating the details of any customer")
print("Press 6 for deleting any user")
choice =int(input("Enter your choice "))
user=Bank()
if choice == 1:
    user.CreateAccount()
    print(user.data)
if choice == 2:
    user.depositM()
if choice == 3:
    user.WithdrawelM()
if choice == 4:
    user.ShowDetails()
if choice == 5:
    user.updatedetails()
if choice == 6:
    user.deleteuser()