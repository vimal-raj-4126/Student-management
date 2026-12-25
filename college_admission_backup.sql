-- MySQL dump 10.13  Distrib 8.0.38, for Win64 (x86_64)
--
-- Host: localhost    Database: college_admission
-- ------------------------------------------------------
-- Server version	8.0.39

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!50503 SET NAMES utf8 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;

--
-- Table structure for table `admins`
--

DROP TABLE IF EXISTS `admins`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `admins` (
  `admin_id` int NOT NULL AUTO_INCREMENT,
  `username` varchar(50) NOT NULL,
  `password_hash` varchar(255) NOT NULL,
  `profile_image` varchar(255) DEFAULT NULL,
  PRIMARY KEY (`admin_id`),
  UNIQUE KEY `username` (`username`)
) ENGINE=InnoDB AUTO_INCREMENT=3 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `admins`
--

LOCK TABLES `admins` WRITE;
/*!40000 ALTER TABLE `admins` DISABLE KEYS */;
INSERT INTO `admins` VALUES (1,'admin','scrypt:32768:8:1$7qHkQeYWQRmulcDT$b7c2205ce6a93971de6f25479900440f04c84fd9a0958bab5a393f8b48709e4ec028e330f11dd6be86d155c75e9c571c0acbc90586dc6961b2edfb32002772fc','admin_1_aea1d29bbc0a662c.jpeg'),(2,'vimal_admin','scrypt:32768:8:1$dCuEf6PeMYvF9Spk$6df0666e4beb365cb96be3c38ec118764c435e3f909033d57aa858149e034971eba475fbf364a8c4c9017b51e1c2420a42ec4929baf2e7bc204641d36305f0b8','admin_2_be8238e080ddde6a.jpeg');
/*!40000 ALTER TABLE `admins` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `application_status_history`
--

DROP TABLE IF EXISTS `application_status_history`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `application_status_history` (
  `history_id` int NOT NULL AUTO_INCREMENT,
  `student_id` int NOT NULL,
  `status` varchar(30) NOT NULL,
  `remarks` text,
  `updated_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`history_id`),
  KEY `student_id` (`student_id`),
  CONSTRAINT `application_status_history_ibfk_1` FOREIGN KEY (`student_id`) REFERENCES `students` (`student_id`)
) ENGINE=InnoDB AUTO_INCREMENT=21 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `application_status_history`
--

LOCK TABLES `application_status_history` WRITE;
/*!40000 ALTER TABLE `application_status_history` DISABLE KEYS */;
INSERT INTO `application_status_history` VALUES (1,1,'Pending','Application submitted','2026-12-17 15:58:38'),(2,5,'Pending','Application submitted','2026-12-17 16:06:10'),(3,6,'Pending','Application submitted','2026-12-17 16:13:33'),(4,7,'Pending','Application submitted','2026-12-17 16:21:11'),(5,7,'Approved','90','2026-12-17 18:58:42'),(6,7,'Approved','90','2026-12-17 19:00:35'),(7,6,'Under Review','91','2026-12-17 19:00:46'),(8,5,'Rejected','80','2026-12-17 19:00:56'),(9,1,'Pending','85','2026-12-17 19:01:06'),(10,8,'Pending','Application submitted','2026-12-18 04:13:11'),(11,8,'Approved','90','2026-12-18 04:15:08'),(12,9,'Pending','Application submitted','2026-12-18 06:02:27'),(13,10,'Pending','Application submitted','2026-12-22 18:04:00'),(14,11,'Pending','Application submitted','2026-12-22 18:38:27'),(15,12,'Pending','Application submitted','2026-12-22 18:43:57'),(16,13,'Pending','Application submitted','2026-12-22 18:53:09'),(17,14,'Pending','Application submitted','2026-12-22 19:05:19'),(18,15,'Pending','Application submitted','2026-12-22 19:12:42'),(19,16,'Pending','Application submitted','2026-12-24 06:40:16'),(20,16,'Approved','80','2026-12-24 06:48:05');
/*!40000 ALTER TABLE `application_status_history` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `applications`
--

DROP TABLE IF EXISTS `applications`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `applications` (
  `application_id` int NOT NULL AUTO_INCREMENT,
  `student_id` int NOT NULL,
  `course_id` int NOT NULL,
  `qualification` varchar(100) DEFAULT NULL,
  `percentage` decimal(5,2) DEFAULT NULL,
  `address` text,
  `status` enum('Pending','Under Review','Approved','Rejected') DEFAULT 'Pending',
  `remarks` text,
  `submitted_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`application_id`),
  UNIQUE KEY `student_id` (`student_id`),
  KEY `course_id` (`course_id`),
  CONSTRAINT `applications_ibfk_1` FOREIGN KEY (`student_id`) REFERENCES `students` (`student_id`),
  CONSTRAINT `applications_ibfk_2` FOREIGN KEY (`course_id`) REFERENCES `courses` (`course_id`)
) ENGINE=InnoDB AUTO_INCREMENT=14 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `applications`
--

LOCK TABLES `applications` WRITE;
/*!40000 ALTER TABLE `applications` DISABLE KEYS */;
INSERT INTO `applications` VALUES (1,1,1,'Other',74.50,'kamalapuam','Pending','85','2026-12-17 15:58:38'),(2,5,1,'Other',75.50,'kamalapuam','Rejected','80','2026-12-17 16:06:10'),(3,6,1,'Other',90.79,'kamalapuam','Under Review','91','2026-12-17 16:13:33'),(4,7,1,'Other',90.40,'7/372,Kamalapuram,Dindigul','Approved','90','2026-12-17 16:21:11'),(5,8,1,'Other',93.60,'Dindigul','Approved','90','2026-12-18 04:13:11'),(6,9,1,'Other',89.91,'Dindigul','Pending',NULL,'2026-12-18 06:02:27'),(7,10,23,'Other',90.00,'Dindigul','Pending',NULL,'2026-12-22 18:04:00'),(8,11,2,'Other',90.00,'Dindigul','Pending',NULL,'2026-12-22 18:38:27'),(9,12,21,'Other',90.00,'kamalapuam','Pending',NULL,'2026-12-22 18:43:57'),(10,13,4,'Other',88.81,'kamalapuam','Pending',NULL,'2026-12-22 18:53:09'),(11,14,5,'Higher Secondary',89.00,'kamalapuam','Pending',NULL,'2026-12-22 19:05:19'),(12,15,21,'Higher Secondary',77.65,'kamalapuam','Pending',NULL,'2026-12-22 19:12:42'),(13,16,21,'Higher Secondary',86.81,'kamalapuam','Approved','80','2026-12-24 06:40:16');
/*!40000 ALTER TABLE `applications` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `courses`
--

DROP TABLE IF EXISTS `courses`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `courses` (
  `course_id` int NOT NULL AUTO_INCREMENT,
  `course_name` varchar(100) NOT NULL,
  `course_code` varchar(20) NOT NULL,
  `seats` int DEFAULT '60',
  `tuition_fee` decimal(10,2) NOT NULL DEFAULT '0.00',
  `admission_fee` decimal(10,2) NOT NULL DEFAULT '0.00',
  `other_fee` decimal(10,2) NOT NULL DEFAULT '0.00',
  PRIMARY KEY (`course_id`),
  UNIQUE KEY `course_code` (`course_code`)
) ENGINE=InnoDB AUTO_INCREMENT=41 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `courses`
--

LOCK TABLES `courses` WRITE;
/*!40000 ALTER TABLE `courses` DISABLE KEYS */;
INSERT INTO `courses` VALUES (1,'Computer Science','CS',60,0.00,0.00,0.00),(2,'Information Technology','IT',60,0.00,0.00,0.00),(3,'Electronics and Communication','ECE',60,0.00,0.00,0.00),(4,'Mechanical Engineering','MECH',60,0.00,0.00,0.00),(5,'Artificial Intelligence','AI',60,0.00,0.00,0.00),(21,'Data Science','DS',70,0.00,0.00,0.00),(23,'Computer Application','CA',30,0.00,0.00,0.00),(40,'BBA','BBA',40,0.00,0.00,0.00);
/*!40000 ALTER TABLE `courses` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `notifications`
--

DROP TABLE IF EXISTS `notifications`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `notifications` (
  `notification_id` int NOT NULL AUTO_INCREMENT,
  `student_id` int NOT NULL,
  `message` varchar(255) NOT NULL,
  `is_read` tinyint(1) DEFAULT '0',
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`notification_id`),
  KEY `student_id` (`student_id`),
  CONSTRAINT `notifications_ibfk_1` FOREIGN KEY (`student_id`) REFERENCES `students` (`student_id`) ON DELETE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `notifications`
--

LOCK TABLES `notifications` WRITE;
/*!40000 ALTER TABLE `notifications` DISABLE KEYS */;
INSERT INTO `notifications` VALUES (1,16,'Your application status has been updated to: Approved. Remarks: 80',0,'2026-12-24 06:48:05');
/*!40000 ALTER TABLE `notifications` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `student_login_activity`
--

DROP TABLE IF EXISTS `student_login_activity`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `student_login_activity` (
  `login_id` int NOT NULL AUTO_INCREMENT,
  `student_id` int NOT NULL,
  `login_time` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `logout_time` timestamp NULL DEFAULT NULL,
  `is_active` tinyint(1) DEFAULT '1',
  PRIMARY KEY (`login_id`),
  KEY `student_id` (`student_id`),
  CONSTRAINT `student_login_activity_ibfk_1` FOREIGN KEY (`student_id`) REFERENCES `students` (`student_id`) ON DELETE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=30 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `student_login_activity`
--

LOCK TABLES `student_login_activity` WRITE;
/*!40000 ALTER TABLE `student_login_activity` DISABLE KEYS */;
INSERT INTO `student_login_activity` VALUES (1,7,'2026-12-19 07:45:27','2026-12-19 07:45:49',0),(2,7,'2026-12-19 11:07:38',NULL,1),(3,7,'2026-12-19 12:06:11',NULL,1),(4,7,'2026-12-22 13:22:41',NULL,1),(5,7,'2026-12-22 13:23:18',NULL,1),(6,8,'2026-12-22 13:24:57','2026-12-22 13:25:50',0),(7,7,'2026-12-22 17:58:47',NULL,1),(8,7,'2026-12-22 18:02:36','2026-12-22 18:08:00',0),(9,10,'2026-12-22 18:08:12','2026-12-22 18:12:03',0),(10,7,'2026-12-22 18:23:28','2026-12-22 18:24:42',0),(11,11,'2026-12-22 18:38:44','2026-12-22 18:51:25',0),(12,11,'2026-12-22 18:41:47',NULL,1),(13,13,'2026-12-22 18:53:27','2026-12-22 19:04:28',0),(14,14,'2026-12-22 19:05:33',NULL,1),(15,14,'2026-12-22 19:09:16','2026-12-22 19:11:06',0),(16,14,'2026-12-22 19:11:12','2026-12-22 19:12:49',0),(17,15,'2026-12-22 19:15:41',NULL,1),(18,15,'2026-12-23 03:01:21',NULL,1),(19,15,'2026-12-23 05:08:03',NULL,1),(20,6,'2026-12-23 14:13:28','2026-12-23 14:20:30',0),(21,6,'2026-12-23 14:53:03',NULL,1),(22,6,'2026-12-23 14:58:47',NULL,1),(23,6,'2026-12-24 06:32:17','2026-12-24 06:40:35',0),(24,16,'2026-12-24 06:41:20',NULL,1),(25,16,'2026-12-24 14:31:00','2026-12-24 14:35:39',0),(26,6,'2026-12-25 10:18:05','2026-12-25 10:18:37',0),(27,16,'2026-12-25 10:28:59','2026-12-25 11:25:08',0),(28,16,'2026-12-25 11:30:16',NULL,1),(29,16,'2026-12-25 11:51:57',NULL,1);
/*!40000 ALTER TABLE `student_login_activity` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `students`
--

DROP TABLE IF EXISTS `students`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `students` (
  `student_id` int NOT NULL AUTO_INCREMENT,
  `application_no` varchar(30) NOT NULL,
  `full_name` varchar(100) NOT NULL,
  `dob` date DEFAULT NULL,
  `email` varchar(120) NOT NULL,
  `phone` varchar(15) NOT NULL,
  `password_hash` varchar(255) NOT NULL,
  `must_change_password` tinyint(1) DEFAULT '1',
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `profile_image` varchar(255) DEFAULT NULL,
  PRIMARY KEY (`student_id`),
  UNIQUE KEY `application_no` (`application_no`),
  UNIQUE KEY `email` (`email`)
) ENGINE=InnoDB AUTO_INCREMENT=17 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `students`
--

LOCK TABLES `students` WRITE;
/*!40000 ALTER TABLE `students` DISABLE KEYS */;
INSERT INTO `students` VALUES (1,'ADM202648010','vimal raj','2006-12-04','vimalraj4126@gmail.com','8122704893','scrypt:32768:8:1$cZqrKV5hAiade1Un$163f1b343b619a6c2b391766d26df0453b4158047edc89c503260b60831cd845cf7a04f742c8a70744bc2243cc2f87796feb2af40d7abe5efeafbad76d6d0666',0,'2026-12-17 15:58:38',NULL),(5,'ADM202630023','vimalraj','2006-12-04','vimalraj2006@gmail.com','8122704893','scrypt:32768:8:1$t2kmtX1mhJ3a9p50$93b18d3cb59107cc295cccf4f1c466dbea5026e875d013a2c320de9764d8ae4e7e03579413e87e2a0d6a15056732c78136b55714dcca53c6ed1cd2f264cce4c5',0,'2026-12-17 16:06:10',NULL),(6,'ADM202628951','sam','2003-06-02','sam1@gmail.com','1234567890','scrypt:32768:8:1$TNbGaqUJxuRf8DXD$3724dc684ce78c0af557824d02e7b6bd5d7df4053eef52299af6338c9188c7a534ca29eee2872b6c0d27c0907ecf11ebff872dec0d4261d1277cc03d4263a24a',0,'2026-12-17 16:13:33',NULL),(7,'ADM202657458','VIMAL','2006-12-04','vimalraj4127@gmail.com','8122704893','scrypt:32768:8:1$qJ4cW9xWollQAJfJ$6fe94aa9bb9eb70cf977acc71bce8e429c75f60195678ca0971fa20d5983de89fc8bee6aef5f34b651c511e1f4a3b6f9d81f2e3aced752ee8af90037366ba326',0,'2026-12-17 16:21:11','student_7_65094da0dfdb4fe0.png'),(8,'ADM202659242','kamaraj','2006-10-11','kamaraj1112@gmail.com','1234567890','scrypt:32768:8:1$Mt3az35ZiCOfApQh$a873b52528249c2e058eda19c433a92d4386a19c5e14567d304c17ceb2950a03a204dc8e70125ade5894551e8fe8378dc7c7c0ee806d90a565bf5de17f742304',0,'2026-12-18 04:13:11',NULL),(9,'ADM202690600','arun','2006-12-04','arun12@gmail.com','1234567890','scrypt:32768:8:1$XZkA4SCMSegCF1Qa$fddac8da78c48a9994fd6032c2e0387b1fb347cd6efabb3e581dd1a29863ee7a7473053b0cf7eac5c1429d9b334fe1c703e766ec0477331b56435e3900c50540',0,'2026-12-18 06:02:27',NULL),(10,'ADM202692779','kumar','2005-12-21','dhanush12@gmail.com','1234567890','scrypt:32768:8:1$dXcnL5k7GOXs4n1e$96df65faae26dd71e895903c35ab6c92d638cc84384167fc72223c3eef8105b571bd6adb2950debcd6186c0757d8d7d1a3dfc67f22e8dee22dfe6dfafd612bed',0,'2026-12-22 18:04:00',NULL),(11,'ADM202630991','nithish','2006-04-23','nithish123@gmail.com','1234567890','scrypt:32768:8:1$RsXhMTkdfF5DFNXq$adb39c9500013650ca9d9a24d1efd9138a517ad82037f84cba9f09dcf64018766625b2fe825a380be2427b29cd37760bded7b31e19934b23eade21a95a785877',0,'2026-12-22 18:38:27',NULL),(12,'ADM202664267','Dhanushkumar','1999-05-23','dhanush2006@gmail.com','1234567890','scrypt:32768:8:1$Nt1rrqV4sZmyT2fi$f4b1efb9ba133ceec94e475382dc6398561262458e7f2cfc789945463a5ccf3ba2fdb09999567c2f4edc30c0afcbc05280e1487735e081b33424edd3190b5670',0,'2026-12-22 18:43:57',NULL),(13,'ADM202635746','Mathaven','2003-12-31','mathaaven1@gmail.com','1234567890','scrypt:32768:8:1$O90t4pSt4CylF6Px$9f458997e661a9985328e5db1ba1154f1625ffd6face7a54ad61bbed2bf86eb829aeb4ab9f7b527d474752b0860ba1331a5f3294aa4262de562fc5900a440fbd',0,'2026-12-22 18:53:09',NULL),(14,'ADM202696919','vinothkumar','2003-07-24','vinoth123@gmail.com','1234567890','scrypt:32768:8:1$H5DUGSBEzGgdI6vr$6a180300136e94045e350cf58674af72f56a1992a7082934e923d3f12caf329bb03927865057fc97f24e0240ae383f759ceeb0f2b6e3cf731616738f2a28a468',0,'2026-12-22 19:05:19',NULL),(15,'ADM202650421','not','2000-12-12','notebook1@gmail.com','1234567890','scrypt:32768:8:1$bsT1bsSnOQdNUo9n$2e5b1b6f92aa2e8e979b47c47dae34637d2b91e70ee2530ea2248b10a06da835628e40b2c825441327b65765fcfa9f231ec16b11b54ef407b67ce93a269b6253',0,'2026-12-22 19:12:42',NULL),(16,'ADM202628128','sara','2007-12-13','sara1@gmail.com','2345678901','scrypt:32768:8:1$Ra6FBtg9MZ1S4fVi$34faab8bfd22d55f901557a0a579427b477fc5c833ac485db81334ca5db6ece4939a037425135b2664008878e934b065a0da80b0c1bca9e5aa4ded21ab5b59da',0,'2026-12-24 06:40:16','student_16_821d1a0ebdcec756.png');
/*!40000 ALTER TABLE `students` ENABLE KEYS */;
UNLOCK TABLES;
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

-- Dump completed on 2026-12-25 19:10:31
