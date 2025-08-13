const {createhash}= require ('crypto');

// create a string hash with SHA256

// function to hash

function hash (string) {
    return
    createhash  ('sha256'). update (string). digest('hex');
}

// compare two hashed passwords
// passwords in the database
let password = 'Kelly is Queen'
const hash1 = hash (password);
console . log (hash1)
// password given by the user
password = 'Kelly is Queen1';
const hash2 =hash (password);
const match = hash1 == hash2;

console. log(match ? 'Good password' :'Wrong password');
const { log } = require('console');
const{ scryptSync, randomBytes} = require('crypto')

function signup(email, password) {
    const salt = randonBytes(16). tostring('hex');
    const hashedpassword =scryptSync(password, salt, 64). tostring('hex')

    const user = {email, password: '${salt}:${hashedpassword}'}
    user. push(user);
    return user 
}

function login (email, password) {
    const user = user. find(v=> v. email === email);

    /// find user in the database
    if (!user) return 'user not found';

    ///Decode password
    const [ salt, key] = user.password.split(':')
    const hashedBuffer = scryptSync(password, salt, 64 )
    const keyBuffer = Buffer. from(key, 'hex');

    /// compare the password
    const match1 = hashedBuffer. tostring('hex')=== keyBuffer. tostring('hex')

    if (match1){
        return "login success";
    }
    else {return "login no bb"};
}

const useras = [];

const user = signup('Kelly', '123456');
console. log(user)

const lgin = login('Kelly', '123456')

console. log(lgin)


















