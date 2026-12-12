#include<iostream>
#include<fstream>
using namespace std;
struct Booking{
    string name,time;
    int people;
};


void booking(){
    Booking b;
    cout<<"Enter customer's name: ";
    cin>>b.name;
    cout<<"Enter number of customers: ";
    cin>>b.people;
    cout<<"Enter time: ";
    cin>>b.time;
    ofstream outFile("booking.txt",ios::app);
    outFile<<"Name\t\tNumber of customers\tTime"<<endl;
    outFile<<b.name<<"\t\t"<<b.people<<"\t"<<b.time<<endl;
    cout<<"Booking Successful!\n";
    outFile.close();
}


void checkbooking(){
    string checkname;
    cout<<"Enter customer's name: ";
    cin>>checkname;
    ifstream inFile("booking.txt");
    string line;
    getline(inFile,line);
    bool find=false;
    while(getline(inFile,line)){
        bool match=true;
        for(int i=0;i<checkname.length();i++){
            if(i>=line.length()||line[i]!=checkname[i]){
                match=false;
                break;
            }
        }
        if(match){
            find=true;
            cout<<"Found booking\n"<<line<<endl;
            break;
        }
    }
    if(!find){
        cout<<"No booking found!"<<endl;
    }
    inFile.close();
}


void menuandprice(){
    ifstream inFile("menu.txt");
    string line;
    if(inFile.is_open()){
        while(getline(inFile,line)){
            cout<<line<<endl;
        }
    }else{
        cout<<"Cannot open menu!"<<endl;
    }
    inFile.close();
}


int points=0;
void Points(int quantity){
    points+=quantity;
}

float Discount(float price){
    if(points>=20){
        price*=0.8;
    }
    return price;
}




float calculateprice(){
    int itemnum,quantity;
    float price=0;
    string item;
    cout<<"How many items would you like to order? : ";
    cin>>itemnum;
    for(int i=0;i<itemnum;i++){
        cout<<"Enter item name: ";
        cin>>item;
        ifstream inFile("menu.txt");
        string line;
        bool found=false;
        while(getline(inFile,line)){
            int pos=line.find("\t");
            if(pos!=string::npos){
                string menuItem=line.substr(0,pos);
                float itemPrice=0;
                for(int j=pos+1;j<line.length();j++){
                    if((line[j]>='0'&&line[j]<='9')||line[j]=='.'){
                        itemPrice=itemPrice*10+(line[j]-'0');
                    }
                }
                if(menuItem==item){
                    cout<<item<<"\t"<<itemPrice<<" Baht"<<endl;
                    cout<<"Enter quantity: ";
                    cin>>quantity;
                    price+=itemPrice*quantity;
                    Points(quantity);
                    found=true;
                    break;
                }
            }
        }
        if(!found){
            cout<<"Item not found!"<<endl;
        }
        inFile.close();
    }
    price=Discount(price);
    return price;
}



int main(){
    int choice=0;
        cout<<"********Cafe Management Program*******"<<endl;
        cout<<"1. Make a booking\n";
        cout<<"2. Check booking\n";
        cout<<"3. View menu\n";
        cout<<"4. Order drinks or bakery\n";
        cout<<"5. Exit the program\n";
        cout<<"What do you want to do?(Enter only number): ";
        cin>>choice;
        if(choice==1){
            booking();
        }else if(choice==2){
            checkbooking();
        }else if(choice==3){
            menuandprice();
        }else if(choice==4){
            float totalPrice=calculateprice();
            cout<<"Total price after discount: "<<totalPrice<<" Baht"<<endl;
        }else if(choice==5){
            cout<<"Thank you for using our service!"<<endl;
        }else{
            cout<<"Invalid choice! Please try again."<<endl;
        }
    return 0;
}
