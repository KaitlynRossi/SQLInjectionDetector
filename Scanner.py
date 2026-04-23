#import necessary libraries
from dataclasses import dataclass
import torch
import ast
import pandas as pd
import os
import numpy as np
from transformers import MobileBertTokenizer, MobileBertForSequenceClassification
from transformers import Trainer, TrainingArguments
from sklearn.metrics import precision_recall_fscore_support, accuracy_score
from sklearn.model_selection import train_test_split
from sklearn.metrics import precision_score, recall_score, f1_score, accuracy_score, confusion_matrix, matthews_corrcoef

# Evaluates model performance on a labeled JSON test dataset.
# Returns standard classification metrics including MCC, precision, recall,
# F1-score, confusion matrix, false positive rate, and false negative rate.
def evaluate(test_file):
    df = pd.read_json(test_file)

    y_true, y_pred = [], []

    for _, row in df.iterrows():
        query = row["query"]
        true_label = int(row["label"])

        pred_label = predict(query)

        y_true.append(true_label)
        y_pred.append(pred_label)

    cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
    tn, fp, fn, tp = cm.ravel()
    fpr = fp / (fp + tn) if (fp + tn) > 0 else 0
    fnr = fn / (fn + tp) if (fn + tp) > 0 else 0

    print("\n===== EVALUATION RESULTS =====")
    print(f"MCC      : {matthews_corrcoef(y_true, y_pred):.4f}")
    print(f"Precision : {precision_score(y_true, y_pred):.4f}")
    print(f"Recall    : {recall_score(y_true, y_pred):.4f}")
    print(f"F1 Score  : {f1_score(y_true, y_pred):.4f}")
    print(f"False Positive Rate: {fpr:.4f}")
    print(f"False Negative Rate: {fnr:.4f}")

    print("\nConfusion Matrix:")
    print(f"TP: {tp}, FP: {fp}, TN: {tn}, FN: {fn}")

# Dataset wrapper for tokenized inputs and labels, compatible with PyTorch and Hugging Face Trainer
class fineTuneDataSet(torch.utils.data.Dataset):
    def __init__(self, encodings, labels):
        self.encodings = encodings
        self.labels = labels
    
    def __getitem__(self, index):
        item = {k: torch.tensor(v[index]) for k, v in self.encodings.items()}
        item["labels"] = torch.tensor(self.labels[index])
        return item
    
    def __len__(self):
        return len(self.labels)

# Computes evaluation metrics during training using model predictions and true labels
# Uses macro averaging to equally weight both classes
def compute_metrics(eval_pred):
    logits, labels = eval_pred
    preds = np.argmax(logits, axis=1)

    precision, recall, f1, _ = precision_recall_fscore_support(
        labels, preds, average='macro'
    )
    acc = accuracy_score(labels, preds)

    return {
        "accuracy": acc,
        "f1": f1,
        "precision": precision,
        "recall": recall
    }

# Fine-tunes the MobileBERT model on a labeled SQL injection dataset
# Includes tokenization, train/test split, and Hugging Face Trainer configuration
def fineTune():
    df = pd.read_json('TrainingSets/python_sqli_dataset.json')

    texts = df["query"].tolist()
    labels = df["label"].astype(int).tolist()

    train_texts, test_texts, train_labels, test_labels = train_test_split(
        texts,
        labels,
        test_size=0.2,
        random_state=42,
        stratify=labels
    )

    train_encodings = tokenizer(
        train_texts,
        truncation=True,
        padding=True,
        max_length=128
    )

    test_encodings = tokenizer(
        test_texts,
        truncation=True,
        padding=True,
        max_length=128
    )

    train_dataset = fineTuneDataSet(train_encodings, train_labels)
    test_dataset = fineTuneDataSet(test_encodings, test_labels)

    trainingArgs = TrainingArguments(
        output_dir="./results",
        num_train_epochs=6,          
        per_device_train_batch_size=8,    
        per_device_eval_batch_size=8,
        learning_rate=3e-5,           
        weight_decay=0.01,                 
        warmup_ratio=0.1,                
        logging_dir="./logs",
        logging_steps=20,
        save_strategy="epoch",
        eval_strategy="epoch",
        load_best_model_at_end=True,
        metric_for_best_model="f1",
    )

    trainer = Trainer(
        model=model,
        args=trainingArgs,
        train_dataset=train_dataset,
        eval_dataset=test_dataset,
        compute_metrics=compute_metrics
    )

    trainer.train()
    trainer.save_model('./fine_tuned_model')
    tokenizer.save_pretrained('./fine_tuned_model')


#THE BELOW CODE IS USED FROM HUGGING FACE (https://huggingface.co/cssupport/mobilebert-sql-injection-detect)
# Load a previously fine-tuned model if available; otherwise initialize a pre-trained model
# and perform fine-tuning on the local dataset
model_path = './fine_tuned_model'

if os.path.exists(model_path):
    tokenizer = MobileBertTokenizer.from_pretrained(model_path)
    model = MobileBertForSequenceClassification.from_pretrained(model_path)
else:
    tokenizer = MobileBertTokenizer.from_pretrained('google/mobilebert-uncased')
    model = MobileBertForSequenceClassification.from_pretrained(
        'cssupport/mobilebert-sql-injection-detect',
        num_labels=2
    )

    fineTune()
    model = MobileBertForSequenceClassification.from_pretrained(model_path)

device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
model.to(device)
model.eval()

def predict(text, threshold = 0.35):
    inputs = tokenizer(text, padding=False, truncation=True, return_tensors='pt', max_length=512)
    input_ids = inputs['input_ids'].to(device)
    attention_mask = inputs['attention_mask'].to(device)

    with torch.no_grad():
        outputs = model(input_ids=input_ids, attention_mask=attention_mask)

    logits = outputs.logits
    probabilities = torch.softmax(logits, dim=1)
    prob_sqli = probabilities[0, 1].item()
    predicted_class = 1 if prob_sqli >= threshold else 0
    return predicted_class, probabilities[0][predicted_class].item()
#THE ABOVE CODE IS USED FROM HUGGING FACE (https://huggingface.co/cssupport/mobilebert-sql-injection-detect)

@dataclass
class Queries:
    query: str
    line: int
    label: str

@dataclass
class QueryInfo:
    query: str
    label: str

#Returns True if the call is a database execute() call invoked
#From a variable likely representing a cursor (e.g., cursor, cur, c)
def checkIsCursorAndExecute(node):
    if isinstance(node.func, ast.Attribute):
            attribute = node.func
            if isinstance(attribute.value, ast.Name):
                callerName = attribute.value.id 
                if('cursor' in callerName.lower() or callerName.lower() in ['cur', 'c']) and attribute.attr == 'execute':
                    return True
    return False

#AST visitor that extracts and reconstructs SQL query strings
#from Python code for downstream classification
class SQLInjectionDetector(ast.NodeVisitor):
    def __init__(self):
        self.arguments = []
        self.assignments = []

#Returns the found query based on node type (BinOps, Constant, Name, or Call)
    def resolve_query(self, node):
        if isinstance(node, ast.Constant):
            return QueryInfo(query=str(node.value),label="")
        if isinstance (node, ast.Name):
            return QueryInfo(query=f"{{{node.id}}}", label="")
        if isinstance (node, ast.JoinedStr):
            parts = []
            for v in node.values:
                if isinstance(v, ast.Constant):
                    parts.append(v.value)
                elif isinstance(v, ast.FormattedValue):
                    if isinstance(v.value, ast.Name):
                        parts.append(f"{{{v.value.id}}}")
            return QueryInfo(query= 'f"' + "".join(parts) + '"', label="FSTRING")
        if isinstance(node, ast.BinOp):
            right = QueryInfo("", "")
            add = QueryInfo("", "")
            addQuery = ''

            left = self.resolve_query(node.left)
            if left is None:
                left = QueryInfo("", "")

            if isinstance(node.op, ast.Add):
                add = self.resolve_query(node.right)
                if add is None:
                    add = QueryInfo("", "")

                if add.query:
                    addQuery = ' + ' + add.query
                else:
                    addQuery = add.query
            else:
                right = self.resolve_query(node.right)
                if right is None:
                    right = QueryInfo("", "")

            return QueryInfo(
                query=left.query + addQuery + right.query,
                label="CONCAT"
            )
        
        if isinstance(node, ast.Call):
            baseQuery = QueryInfo(query="", label="")
            if isinstance(node.func, ast.Attribute) and node.func.attr == "format":
                baseQuery = self.resolve_query(node.func.value)
                for arg in node.args:
                    replaceVal = self.resolve_query(arg)
                    baseQuery.query = baseQuery.query.replace("{}", f"{replaceVal.query if replaceVal else ""}", 1)
                return QueryInfo(baseQuery.query if baseQuery else "", label="FORMAT")
            if isinstance(node.func, ast.Attribute):
                if node.func.attr == "execute":
                    if node.args:
                        return self.resolve_query(node.args[0])
            return baseQuery

#Visits call and determines whether further traversal is required
    def visit_Call(self, node):
        resolved = QueryInfo("", "")
        if checkIsCursorAndExecute(node):
            for arg in node.args:
                if isinstance(arg, ast.Name):
                    variable = arg.id
                    foundVariable = next(
                        (assign for assign in self.assignments if assign["id"] == variable),
                        None
                    )
                    if foundVariable:
                        resolved.query = foundVariable["query"]
                        resolved.label = foundVariable["label"]
                        self.assignments = [assign for assign in self.assignments 
                                             if not (assign["line"] == foundVariable["line"] and
                                                     assign["query"] == foundVariable["query"])
                                         ]
                    else:
                        resolved.query = f"{{{variable}}}"
                else:
                    resolved = self.resolve_query(arg)
                if resolved:
                    self.arguments.append(Queries(resolved.query, node.lineno, resolved.label))
                    break
            return
        self.generic_visit(node)

#Visits assign and creates alist of all assignments for later access
    def visit_Assign(self, node):
        resolved = QueryInfo("", "")
        var_id = ''

        if isinstance(node.value, ast.Call) and node.value.func.attr != "format":
            if isinstance(node.value.func, ast.Attribute):
                func = node.value.func
                base = func.value
                method = func.attr

                if isinstance(base, ast.Name):
                    var_id = base.id
                elif isinstance(base, ast.Attribute):
                    var_id = base.attr  

                foundVariable = next(
                    (a for a in self.assignments if a["id"] == var_id),
                    None
                )

                base_query = foundVariable["query"] if foundVariable else f"{{{var_id}}}"

                if method == "replace" and len(node.value.args) >= 2:
                    old = self.resolve_query(node.value.args[0])
                    new = self.resolve_query(node.value.args[1])
                    resolved.query = base_query.replace(old.query if old else "", new.query if new else "")
                    if not foundVariable:
                        return
                    self.assignments = [assign for assign in self.assignments 
                                            if not (assign["line"] == foundVariable["line"] and
                                                    assign["query"] == foundVariable["query"])
                                        ]
                else:
                    resolved.query = base_query

            else:
                resolved = self.resolve_query(node.value)
            if resolved:
                self.assignments.append({
                    "id": var_id,
                    "query": resolved.query,
                    "line": node.lineno,
                    "label": resolved.label
                })

            return
        
        resolved = self.resolve_query(node.value)

        for target in node.targets:
            if isinstance(target, ast.Name):
                var_id = target.id

        if resolved:
            self.assignments.append({
                 "id": var_id,
                "query": resolved.query,
                "line": node.lineno,
                "label": resolved.label
            })

            self.generic_visit(node)

#Main function which parses the AST to pass into SQLInjectionDetector() 
#Traverses returned queries, passes them to the model, and writes the prediction and query information to testOutput.txt   
def detectSqli(file, path):
    #Uncomment this out if using a test.json to evaluate model performance
    #evaluate(test_file=path,)
    try:
        tree = ast.parse(file)
    except SyntaxError:
        print("Skipping file: not valid Python 3 syntax")
        return
    #print(ast.dump(tree, indent=4))
    detector = SQLInjectionDetector()
    detector.visit(tree)

    for arg in detector.arguments:
        #Assigns heuristic reasoning based on how the query was constructed
        #(e.g., concatenation, formatting, f-strings), which are common sources of SQL injection vulnerabilities
        reason = ''
        if arg.label == 'FORMAT':
            reason = 'formatting can be unsafe in query construction'
        elif arg.label == 'CONCAT':
            reason = 'concatenation can be unsafe in query construction'
        elif arg.label == 'FSTRING':
            reason = 'formatted string literals can be unsafe in query construction'

        predicted_class, confidence = predict(arg.query)
        with open("testOutput.txt", "a") as file:
            if(arg.query != ""):
                file.write(f"Detecting SQL Injection for {arg.query} on line: {arg.line}\n")
                file.write(f"In file {path}\n")

                if predicted_class > 0.7:
                    file.write("Prediction: SQL Injection Detected\n")
                    if reason != '':
                        file.write(f"{reason}\n")
                else:
                    file.write("Prediction: No SQL Injection Detected\n")

                file.write(f"\nConfidence: {confidence:.2f}\n\n")