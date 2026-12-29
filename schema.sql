CREATE TABLE users (id INT PRIMARY KEY AUTO_INCREMENT, username VARCHAR(80), password VARCHAR(120), role VARCHAR(20));
CREATE TABLE bookings (id INT PRIMARY KEY AUTO_INCREMENT, user_id INT, customer VARCHAR(80), car VARCHAR(80), pickup VARCHAR(80), price INT);
CREATE TABLE comments (id INT PRIMARY KEY AUTO_INCREMENT, author VARCHAR(80), body TEXT);
INSERT INTO users(username,password,role) VALUES ('alice','alice123','customer'),('bob','bob123','customer'),('admin','Violet!Comet_7Qz#2049','admin');
INSERT INTO bookings(user_id,customer,car,pickup,price) VALUES (1,'alice','Swift Comet','London','120'),(2,'bob','Swift Ranger','Manchester','240'),(1,'alice','Swift Nova','Bristol','180');
INSERT INTO comments(author,body) VALUES ('alice','Great cars and quick pickup!'),('bob','The orange theme is excellent.');
